import { createClient } from "npm:@supabase/supabase-js@2";

const corsHeaders = {
  "Access-Control-Allow-Headers":
    "authorization, x-client-info, apikey, content-type, x-hub-signature-256",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Origin": "*",
};

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { ...corsHeaders, "Content-Type": "application/json" },
  });
}

function timingSafeEqual(left: string, right: string): boolean {
  if (left.length !== right.length) return false;

  let difference = 0;
  for (let index = 0; index < left.length; index += 1) {
    difference |= left.charCodeAt(index) ^ right.charCodeAt(index);
  }
  return difference === 0;
}

async function sha256Hex(value: string): Promise<string> {
  const bytes = new TextEncoder().encode(value);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return Array.from(new Uint8Array(digest))
    .map((byte) => byte.toString(16).padStart(2, "0"))
    .join("");
}

async function verifyMetaSignature(
  rawBody: string,
  signatureHeader: string | null,
  appSecret: string,
): Promise<boolean> {
  if (!signatureHeader?.startsWith("sha256=")) return false;

  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(appSecret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const signatureBytes = await crypto.subtle.sign(
    "HMAC",
    key,
    new TextEncoder().encode(rawBody),
  );
  const expected = Array.from(new Uint8Array(signatureBytes))
    .map((byte) => byte.toString(16).padStart(2, "0"))
    .join("");

  return timingSafeEqual(signatureHeader.slice("sha256=".length), expected);
}

async function extractEvents(payload: Record<string, unknown>): Promise<
  Array<{
    providerEventId: string;
    eventType: "message" | "status" | "notification";
    payload: Record<string, unknown>;
  }>
> {
  const events: Array<{
    providerEventId: string;
    eventType: "message" | "status" | "notification";
    payload: Record<string, unknown>;
  }> = [];

  const entries = Array.isArray(payload.entry) ? payload.entry : [];
  for (const rawEntry of entries) {
    if (!rawEntry || typeof rawEntry !== "object") continue;
    const entry = rawEntry as Record<string, unknown>;
    const changes = Array.isArray(entry.changes) ? entry.changes : [];

    for (const rawChange of changes) {
      if (!rawChange || typeof rawChange !== "object") continue;
      const change = rawChange as Record<string, unknown>;
      const value = change.value && typeof change.value === "object"
        ? change.value as Record<string, unknown>
        : {};
      const messages = Array.isArray(value.messages) ? value.messages : [];
      const statuses = Array.isArray(value.statuses) ? value.statuses : [];

      for (const rawMessage of messages) {
        if (!rawMessage || typeof rawMessage !== "object") continue;
        const message = rawMessage as Record<string, unknown>;
        const id = typeof message.id === "string" ? message.id : "";
        events.push({
          providerEventId: id || `message-${crypto.randomUUID()}`,
          eventType: "message",
          payload: { entry, change, message },
        });
      }

      for (const rawStatus of statuses) {
        if (!rawStatus || typeof rawStatus !== "object") continue;
        const status = rawStatus as Record<string, unknown>;
        const id = typeof status.id === "string" ? status.id : "";
        const statusName = typeof status.status === "string"
          ? status.status
          : "unknown";
        const timestamp = typeof status.timestamp === "string"
          ? status.timestamp
          : "";
        const recipient = typeof status.recipient_id === "string"
          ? status.recipient_id
          : "";
        const statusIdentity = [id, statusName, timestamp, recipient]
          .filter(Boolean)
          .join(":");
        events.push({
          providerEventId: statusIdentity
            ? `status-${await sha256Hex(statusIdentity)}`
            : `status-${crypto.randomUUID()}`,
          eventType: "status",
          payload: { entry, change, status },
        });
      }

      if (messages.length === 0 && statuses.length === 0) {
        const notificationIdentity = JSON.stringify({ entry, change });
        events.push({
          providerEventId: `notification-${await sha256Hex(
            notificationIdentity,
          )}`,
          eventType: "notification",
          payload: { entry, change },
        });
      }
    }
  }

  return events;
}

Deno.serve(async (request: Request) => {
  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: corsHeaders });
  }

  const verifyToken = Deno.env.get("WHATSAPP_VERIFY_TOKEN");
  const appSecret = Deno.env.get("META_APP_SECRET");
  const supabaseUrl = Deno.env.get("SUPABASE_URL");
  const serviceRoleKey = Deno.env.get("SUPABASE_SERVICE_ROLE_KEY");

  if (!verifyToken) {
    console.error("Missing WHATSAPP_VERIFY_TOKEN secret");
    return jsonResponse({ error: "Webhook is not configured" }, 500);
  }

  if (request.method === "GET") {
    const url = new URL(request.url);
    const mode = url.searchParams.get("hub.mode");
    const suppliedToken = url.searchParams.get("hub.verify_token") ?? "";
    const challenge = url.searchParams.get("hub.challenge") ?? "";

    if (
      mode === "subscribe" &&
      challenge &&
      timingSafeEqual(suppliedToken, verifyToken)
    ) {
      return new Response(challenge, {
        status: 200,
        headers: { ...corsHeaders, "Content-Type": "text/plain" },
      });
    }

    return jsonResponse({ error: "Forbidden" }, 403);
  }

  if (request.method !== "POST") {
    return jsonResponse({ error: "Method not allowed" }, 405);
  }

  if (!appSecret) {
    console.error("Missing META_APP_SECRET secret");
    return jsonResponse({
      error: "Webhook signature verification is not configured",
    }, 500);
  }

  if (!supabaseUrl || !serviceRoleKey) {
    console.error("Missing Supabase Edge Function service credentials");
    return jsonResponse({ error: "Webhook storage is not configured" }, 500);
  }

  const rawBody = await request.text();
  const validSignature = await verifyMetaSignature(
    rawBody,
    request.headers.get("x-hub-signature-256"),
    appSecret,
  );
  if (!validSignature) {
    return jsonResponse({ error: "Invalid signature" }, 403);
  }

  let payload: Record<string, unknown>;
  try {
    payload = JSON.parse(rawBody) as Record<string, unknown>;
  } catch {
    return jsonResponse({ error: "Invalid JSON" }, 400);
  }

  if (payload.object !== "whatsapp_business_account") {
    return jsonResponse({ error: "Unexpected webhook object" }, 400);
  }

  const supabase = createClient(supabaseUrl, serviceRoleKey, {
    auth: { persistSession: false, autoRefreshToken: false },
  });
  const extractedEvents = await extractEvents(payload);
  const fallbackId = await sha256Hex(rawBody);
  const events = extractedEvents.length > 0 ? extractedEvents : [{
    providerEventId: `notification-${fallbackId}`,
    eventType: "notification" as const,
    payload,
  }];

  let inserted = 0;
  let ignored = 0;

  for (const event of events) {
    const { data: existing } = await supabase
      .from("whatsapp_webhook_events")
      .select("id")
      .eq("provider_event_id", event.providerEventId)
      .maybeSingle();

    if (existing) {
      ignored += 1;
      continue;
    }

    const { error } = await supabase
      .from("whatsapp_webhook_events")
      .insert({
        provider_event_id: event.providerEventId,
        event_type: event.eventType,
        payload: event.payload,
      });

    if (error) {
      if (error.code === "23505") {
        ignored += 1;
      } else {
        console.error("Unable to store WhatsApp webhook event", error);
        return jsonResponse({ error: "Unable to store webhook event" }, 500);
      }
    } else {
      inserted += 1;
    }
  }

  return jsonResponse({ status: "received", inserted, ignored });
});
