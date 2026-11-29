"""Rule-based customer chat using only the supplied restaurant data."""

import re
import unicodedata
from dataclasses import dataclass, field
from difflib import SequenceMatcher


@dataclass
class ChatResult:
    reply: str
    response_type: str
    products: list[dict] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    cart_action: dict | None = None
    needs_human: bool = False


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower())
    return " ".join(re.findall(r"[a-z0-9]+", "".join(
        char for char in text if not unicodedata.combining(char)
    )))


STOP_WORDS = set(
    "a al algo anade anadir agregar agregame agrega al carrito con cuanto cuesta dame de del "
    "disponible disponibilidad el en es esta hay la las los me mi mu es para pedir "
    "precio producto productos poner pon quiero quisiera buscar busco consultar consulta quitar quita elimina eliminar cambia "
    "cambiar cantidad modifica modificar recomendame recomiendame recomiendas recomienda recomendar "
    "un una unas unos por favor tiene tienen tienes vale valor ver y que cual cuanto costaria "
    "dos tres cuatro cinco seis siete ocho nueve diez uno mas menos hasta maximo "
    "barato barata economico economica relacionado relacionados relacionada relacionadas "
    "similar similares parecido parecida parecidos populares popular vendido vendidos "
    "sugiereme sugiere sugerir sugerencia".split()
)
NUMBER_WORDS = {
    "un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4,
    "cinco": 5, "seis": 6, "siete": 7, "ocho": 8, "nueve": 9, "diez": 10,
}
ORDER_LABELS = {
    "pendiente": "pendiente", "aceptado": "aceptado", "recibido": "recibido",
    "en_preparacion": "en preparación", "en_camino": "en camino",
    "listo_despacho": "listo para despacho", "entregado": "entregado", "cancelado": "cancelado",
}
PAYMENT_LABELS = {"pending": "pendiente", "approved": "aprobado", "rejected": "rechazado"}


def word_root(word: str) -> str:
    if len(word) > 5 and word.endswith("es"):
        return word[:-2]
    if len(word) > 4 and word.endswith("s"):
        return word[:-1]
    return word


def significant_words(text: str) -> list[str]:
    return [word_root(word) for word in normalize(text).split()
            if word not in STOP_WORDS and not word.isdigit()]


PRODUCT_SYNONYMS = {
    "hamburguesa": {"hamburguesa", "burger", "burguer"},
    "burger": {"hamburguesa", "burger", "burguer"},
    "papas": {"papa", "papas", "patatas", "fritas"},
    "patatas": {"papa", "papas", "patatas", "fritas"},
    "gaseosa": {"gaseosa", "refresco", "soda", "bebida"},
    "refresco": {"gaseosa", "refresco", "soda", "bebida"},
    "bebida": {"gaseosa", "refresco", "soda", "bebida", "jugo"},
    "jugo": {"gaseosa", "refresco", "soda", "bebida", "jugo"},
    "pollo": {"pollo", "pechuga", "alitas"},
    "vegetariano": {"vegetariano", "vegetal", "verduras", "ensalada"},
}


def _word_matches(query_word: str, candidate_word: str) -> bool:
    if query_word == candidate_word:
        return True
    if candidate_word in PRODUCT_SYNONYMS.get(query_word, set()):
        return True
    if query_word in PRODUCT_SYNONYMS.get(candidate_word, set()):
        return True
    return (
        len(query_word) >= 4 and len(candidate_word) >= 4
        and SequenceMatcher(None, query_word, candidate_word).ratio() >= 0.84
    )


def find_products(text: str, products: list[dict]) -> list[dict]:
    """Busca por nombre, categoría y descripción usando similitud léxica local."""
    query = significant_words(text)
    if not query:
        return []
    scored = []
    for product in products:
        name_words = significant_words(product.get("name", ""))
        detail_words = significant_words(
            " ".join((product.get("description", ""), product.get("category", "") or ""))
        )
        if not name_words and not detail_words:
            continue
        score = 0.0
        for word in query:
            if any(_word_matches(word, candidate) for candidate in name_words):
                score += 1.0
            elif any(_word_matches(word, candidate) for candidate in detail_words):
                score += 0.68
        coverage = score / len(query)
        # Una sola palabra de búsqueda puede coincidir con el nombre o la descripción.
        threshold = 0.55 if len(query) == 1 else 0.62
        if score > 0 and coverage >= threshold:
            scored.append((coverage, score, product))
    if not scored:
        return []
    highest = max(score for score, _, _ in scored)
    return [product for score, _, product in scored if score >= highest - 0.03][:6]


def quantity(text: str, *, after_to: bool = False) -> int | None:
    text = normalize(text)
    if after_to:
        match = re.search(r"\b(?:a|en)\s+(\d+|uno|una|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez)\b", text)
    else:
        match = re.search(
            r"\b(?:agrega|agregar|agregame|anade|anadir|pon|poner|quita|quitar|elimina|eliminar)"
            r"\s+(?:me\s+)?(?:al\s+carrito\s+)?(\d+|un|una|uno|dos|tres|cuatro|cinco|seis|siete|ocho|nueve|diez)\b",
            text,
        )
    if not match:
        return None
    value = match.group(1)
    return int(value) if value.isdigit() else NUMBER_WORDS[value]


def detect_intent(text: str) -> str:
    text = normalize(text)
    # Frases equivalentes habituales: no dependemos de una coincidencia literal única.
    if re.search(r"\b(humano|asesor|persona|agente|empleado|administrador|representante)\b", text) or any(
        phrase in text for phrase in (
            "hablar con alguien", "persona real", "alguien del equipo",
            "que me atienda alguien", "atencion personalizada", "hablar con un empleado",
            "quiero un operador", "necesito ayuda de una persona", "hablar con soporte",
            "necesito que me atiendan", "quiero un asesor humano",
        )
    ):
        return "human"
    if re.search(r"\b(quita|quitar|elimina|eliminar|remueve|remover)\b", text):
        return "remove_cart"
    if re.search(r"\b(cambia|cambiar|modifica|modificar|ajusta|ajustar)\b", text) and re.search(r"\b(cantidad|carrito)\b", text):
        return "set_cart"
    if re.search(r"\b(agrega|agregar|agregame|anade|anadir|pon|poner)\b", text):
        return "add_cart"
    if re.search(r"\b(carrito|cesta|canasta|bolsa de compra|mis productos)\b", text):
        return "cart"
    if re.search(r"\b(pedido|orden|seguimiento|rastrear|rastreo|donde va|cuando llega|mi compra)\b", text):
        return "order"
    if re.search(r"\b(recomienda|recomendame|recomiendame|recomiendas|recomendar|sugiere|sugiereme|sugerir|sugerencia|mas vendidos?|antoja|antojado|hambre|algo ligero|algo economico)\b", text) or any(
        phrase in text for phrase in ("que puedo comer", "que me sugieres", "algo para cenar", "no se que pedir", "sorprendeme")
    ):
        return "recommend"
    if re.search(r"\b(horario|horarios|abren|direccion|ubicacion|envio|domicilio|pago|pagos|promocion|promociones)\b", text):
        return "faq"
    if re.search(r"\b(precio|precios|cuanto cuesta|cuanto vale|cuesta|valor|costaria)\b", text):
        return "price"
    if re.search(r"\b(disponible|disponibilidad|tienen|tienes|hay)\b", text):
        return "availability"
    if re.search(r"\b(menu|carta|que venden|que ofrecen|que tienen para comer)\b", text):
        return "menu"
    if re.search(r"\b(descripcion|tipo de restaurante|sobre el restaurante)\b", text):
        return "restaurant_info"
    if re.search(r"\b(ayuda|opciones|que puedes hacer)\b", text):
        return "help"
    if re.search(r"\b(adios|chao|hasta luego|nos vemos)\b", text):
        return "goodbye"
    if re.search(r"\b(hola|buenas|buenos dias|buenas tardes|buenas noches)\b", text):
        return "greeting"
    return "search"


def resolve_products(text: str, products: list[dict], history: list[dict]) -> list[dict]:
    matches = find_products(text, products)
    if matches or significant_words(text):
        return matches
    for item in reversed(history):
        if item.get("role") == "user":
            matches = find_products(item.get("content", ""), products)
            if len(matches) == 1:
                return matches
    return []


def respond(
    text: str, restaurant: dict, products: list[dict], cart: list[dict],
    order: dict | None, history: list[dict], product_id: int | None = None,
    popularity: dict[int, int] | None = None,
) -> ChatResult:
    intent = detect_intent(text)
    available = [product for product in products if product["available"]]
    matches = resolve_products(text, products, history)
    if product_id is not None and intent == "add_cart":
        matches = [product for product in products if product["id"] == product_id]

    if intent == "human":
        return ChatResult("Solicité atención humana. El restaurante podrá revisar tu solicitud.", intent, needs_human=True)
    if intent == "greeting":
        return ChatResult(f"¡Hola! Soy el asistente de {restaurant['name']}. Puedo ayudarte con el menú y tu carrito.", intent, actions=["menu", "cart"])
    if intent == "goodbye":
        return ChatResult("¡Hasta luego! Gracias por visitarnos.", intent)
    if intent == "help":
        return ChatResult("Puedo mostrar el menú, consultar precios y disponibilidad, ayudarte con el carrito o revisar un pedido con su token.", intent, actions=["menu", "cart", "tracking"])
    if intent == "faq":
        return ChatResult("No tengo esa información registrada. Puedes solicitar atención humana al restaurante.", intent)
    if intent == "restaurant_info":
        info = restaurant.get("description") or "No hay una descripción registrada."
        return ChatResult(f"{restaurant['name']} ({restaurant['business_type']}): {info}", intent)
    if intent == "order":
        if not order:
            return ChatResult("Para consultar tu pedido, utiliza la opción de seguimiento con tu token seguro.", intent, actions=["tracking"])
        total = f"${order['total']:.2f}" if order["total"] is not None else "no registrado"
        status = ORDER_LABELS.get(order["status"], order["status"] or "no registrado")
        payment = PAYMENT_LABELS.get(order["payment_status"], order["payment_status"] or "no registrado")
        return ChatResult(
            f"El estado de tu pedido es: {status}. Estado del pago: {payment}. Total: {total}.",
            intent, actions=["tracking"],
        )
    if intent == "cart":
        if not cart:
            return ChatResult("Tu carrito está vacío.", intent, actions=["menu"])
        names = {product["id"]: product for product in products}
        lines = []
        for item in cart:
            product = names.get(item["product_id"])
            if product:
                lines.append(f"{item['quantity']} × {product['name']} (${product['price']:.2f} c/u)")
            else:
                lines.append(f"{item['quantity']} × producto no disponible en el menú")
        return ChatResult("Tu carrito: " + "; ".join(lines) + ".", intent, actions=["cart"])
    if intent == "menu":
        return ChatResult(
            "Estos son los productos disponibles:" if available else "Este restaurante aún no tiene productos disponibles.",
            intent, products=available[:10], actions=["menu"],
        )
    if intent == "recommend":
        popular = bool(re.search(r"\b(popular|populares|mas vendidos?)\b", normalize(text)))
        if significant_words(text) and not matches:
            return ChatResult("No encontré ese producto para buscar alternativas. Puedo mostrarte el menú.", "unknown", actions=["menu"])
        budget = re.search(
            r"\b(hasta|menos de|m[aá]ximo(?: de)?)\s*\$?\s*(\d+(?:[.,]\d+)?)",
            text.lower(),
        )
        candidates = [
            p for p in available if not budget or (
                p["price"] < float(budget.group(2).replace(",", "."))
                if budget.group(1) == "menos de"
                else p["price"] <= float(budget.group(2).replace(",", "."))
            )
        ]
        if re.search(r"\b(barato|barata|economico|economica)\b", normalize(text)):
            candidates.sort(key=lambda product: product["price"])
        if matches:
            matched_ids = {p["id"] for p in matches}
            if re.search(r"\b(similar|similares|relacionado|relacionados|relacionada|relacionadas|parecido|parecidos)\b", normalize(text)):
                words = {word for p in matches for word in significant_words(p["name"])}
                candidates = [p for p in candidates if p["id"] not in matched_ids
                              and words.intersection(significant_words(p["name"]))]
            else:
                candidates = [p for p in candidates if p["id"] in matched_ids]
        if popular and popularity:
            candidates = [p for p in candidates if popularity.get(p["id"], 0) > 0]
            candidates.sort(key=lambda product: popularity[product["id"]], reverse=True)
        if not candidates:
            return ChatResult("No encontré alternativas disponibles con esos criterios. Puedo mostrarte el menú.", intent, actions=["menu"])
        if popular and popularity:
            intro = "Estas opciones son las más vendidas entre los pedidos pagados registrados:"
        elif popular:
            intro = "No tengo datos de popularidad. Puedes considerar estas opciones disponibles:"
        else:
            intro = "Puedes considerar estas opciones disponibles:"
        return ChatResult(intro, intent, products=candidates[:5], actions=["menu"])
    if intent in {"add_cart", "remove_cart", "set_cart", "price", "availability", "search"}:
        if len(matches) > 1:
            return ChatResult("Encontré varias opciones. Indícame cuál prefieres.", "clarify", products=matches)
        if not matches:
            return ChatResult("No encontré ese producto. Indícame su nombre o consulta el menú.", "unknown", actions=["menu"])
        product = matches[0]
        if intent == "price":
            return ChatResult(f"{product['name']} cuesta ${product['price']:.2f}.", intent, products=matches)
        if intent == "availability":
            state = "está disponible" if product["available"] else "no está disponible actualmente"
            return ChatResult(f"{product['name']} {state}.", intent, products=matches)
        if intent == "search":
            state = "disponible" if product["available"] else "no disponible"
            description = f" {product['description']}" if product["description"] else ""
            return ChatResult(f"{product['name']}: ${product['price']:.2f}, {state}.{description}", "product", products=matches)
        existing = next((item["quantity"] for item in cart if item["product_id"] == product["id"]), None)
        if intent == "add_cart":
            if not product["available"]:
                return ChatResult(f"{product['name']} no está disponible actualmente.", "availability", products=matches)
            amount = quantity(text)
            if amount is not None and (amount < 1 or amount > 1000):
                return ChatResult("Indica una cantidad entre 1 y 1000.", "clarify")
            amount = amount if amount is not None else 1
            return ChatResult(f"Acción de carrito: agregar {amount} × {product['name']}.", intent, products=matches,
                              actions=["cart"], cart_action={"type": "add", "product": product, "quantity": amount})
        if existing is None:
            return ChatResult(f"{product['name']} no está en tu carrito.", intent, actions=["cart"])
        amount = quantity(text, after_to=True) if intent == "set_cart" else quantity(text)
        if intent == "set_cart" and amount is None:
            return ChatResult("Indica la cantidad deseada, por ejemplo: cambia la cantidad de sopa a 2.", "clarify")
        if amount is not None and amount > 1000:
            return ChatResult("Indica una cantidad entre 0 y 1000.", "clarify")
        if intent == "remove_cart" and amount == 0:
            return ChatResult("Indica una cantidad mayor que cero.", "clarify")
        if intent == "set_cart" and amount and not product["available"]:
            return ChatResult(f"{product['name']} no está disponible actualmente.", "availability")
        remaining = amount if intent == "set_cart" else max(0, existing - amount) if amount else 0
        action = "set" if remaining else "remove"
        return ChatResult(f"Acción de carrito: actualizar {product['name']}.", intent, actions=["cart"],
                          cart_action={"type": action, "product": product, "quantity": remaining})

    return ChatResult(
        "No estoy seguro de haber entendido. Puedo mostrarte el menú, buscar un producto, revisar tu carrito o consultar un pedido. Si prefieres, también puedo conectarte con una persona del restaurante.",
        "unknown", actions=["menu", "tracking"],
    )
