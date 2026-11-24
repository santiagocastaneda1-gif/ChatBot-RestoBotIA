import { useEffect, useState } from "react";
import { english } from "./english.js";

export const LANGUAGE_KEY = "restobot_language";
export const THEME_KEY = "restobot_theme";

const translations = {
  es: {
    customer: "Soy cliente",
    restaurant: "Soy dueño de restaurante",
    customerText: "Explora restaurantes, consulta menús y realiza pedidos.",
    restaurantText: "Gestiona tu establecimiento, menú y pedidos.",
    publicExperience: "Experiencia pública",
    restaurantSpace: "Espacio operativo",
    welcome: "Bienvenido a RestoBot AI",
    choose: "¿Cómo quieres usar la plataforma?",
    plans: "Ver planes",
    login: "Iniciar sesión",
    createAccount: "Crear cuenta",
    back: "Volver",
    backHome: "Volver al inicio",
    logout: "Cerrar sesión",
    restaurants: "Restaurantes",
    menu: "Menú",
    cart: "Carrito",
    tracking: "Seguir pedido",
    loading: "Cargando...",
    noRestaurants: "No hay restaurantes disponibles",
    viewMenu: "Ver menú",
    add: "Agregar",
    quantity: "Cantidad",
    total: "Total",
    confirmOrder: "Confirmar pedido",
    phone: "Teléfono",
    address: "Dirección",
    notes: "Notas",
    assistant: "Asistente inteligente",
    closeChat: "Cerrar chat",
    send: "Enviar",
  },
  en: {
    customer: "I'm a customer",
    restaurant: "I'm a restaurant owner",
    customerText: "Explore restaurants, browse menus and place orders.",
    restaurantText: "Manage your establishment, menu and orders.",
    publicExperience: "Public experience",
    restaurantSpace: "Operations space",
    welcome: "Welcome to RestoBot AI",
    choose: "How do you want to use the platform?",
    plans: "View plans",
    login: "Log in",
    createAccount: "Create account",
    back: "Go back",
    backHome: "Back to home",
    logout: "Log out",
    restaurants: "Restaurants",
    menu: "Menu",
    cart: "Cart",
    tracking: "Track order",
    loading: "Loading...",
    noRestaurants: "No restaurants are available",
    viewMenu: "View menu",
    add: "Add",
    quantity: "Quantity",
    total: "Total",
    confirmOrder: "Confirm order",
    phone: "Phone",
    address: "Address",
    notes: "Notes",
    assistant: "Smart assistant",
    closeChat: "Close chat",
    send: "Send",
  },
};

export function getLanguage() {
  return localStorage.getItem(LANGUAGE_KEY) === "en" ? "en" : "es";
}

export function getTheme() {
  return localStorage.getItem(THEME_KEY) === "dark" ? "dark" : "light";
}

export function t(key) {
  const language = getLanguage();
  return translations[language][key] || (language === "en" ? english[key] : undefined) || key;
}

export function setLanguage(language) {
  localStorage.setItem(LANGUAGE_KEY, language === "en" ? "en" : "es");
  document.documentElement.lang = language === "en" ? "en" : "es";
  window.dispatchEvent(new Event("restobot-preferences"));
}

export function setTheme(theme) {
  const nextTheme = theme === "dark" ? "dark" : "light";
  localStorage.setItem(THEME_KEY, nextTheme);
  document.documentElement.dataset.theme = nextTheme;
  window.dispatchEvent(new Event("restobot-preferences"));
}

export function usePreferences() {
  const [language, updateLanguage] = useState(getLanguage());
  const [theme, updateTheme] = useState(getTheme());

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    const sync = () => {
      updateLanguage(getLanguage());
      updateTheme(getTheme());
    };
    window.addEventListener("restobot-preferences", sync);
    return () => window.removeEventListener("restobot-preferences", sync);
  }, [theme]);

  return { language, theme, setLanguage, setTheme };
}
