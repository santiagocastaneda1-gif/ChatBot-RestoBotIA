import { createClient } from "@supabase/supabase-js";

const env = import.meta.env || {};
const url =
  env.VITE_SUPABASE_URL ||
  "https://zoxadvvbqxjioybfkomr.supabase.co";
const publishableKey =
  env.VITE_SUPABASE_PUBLISHABLE_KEY ||
  "sb_publishable_adOomBxa5R59lN6cf5s_lw_qwbM9cWu";

export const supabase = createClient(url, publishableKey);
