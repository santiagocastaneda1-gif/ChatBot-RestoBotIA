import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App.jsx";
import "./styles.css";

document.documentElement.dataset.theme =
  localStorage.getItem("restobot_theme") === "dark" ? "dark" : "light";
document.documentElement.lang =
  localStorage.getItem("restobot_language") === "en" ? "en" : "es";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <BrowserRouter><App /></BrowserRouter>
  </React.StrictMode>
);
