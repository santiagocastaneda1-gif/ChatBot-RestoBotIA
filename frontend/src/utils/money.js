// Formato monetario de RestoBot IA: pesos colombianos, sin decimales.
// Los valores se conservan numéricos en la API y en la base de datos.
const copFormatter = new Intl.NumberFormat("es-CO", {
  style: "currency",
  currency: "COP",
  minimumFractionDigits: 0,
  maximumFractionDigits: 0,
});

export function formatMoney(value) {
  const amount = Number(value ?? 0);
  if (!Number.isFinite(amount)) return copFormatter.format(0);
  return copFormatter.format(amount);
}
