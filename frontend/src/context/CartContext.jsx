import { createContext, useCallback, useContext, useEffect, useState } from "react";
import api from "../api.js";
import { useAuth } from "./AuthContext.jsx";

const EMPTY = { count: 0, subtotal: "0", delivery_fee: "0", total: "0", needs_prescription: false };
const CartContext = createContext(null);

export function CartProvider({ children }) {
  const { user } = useAuth();
  const [summary, setSummary] = useState(EMPTY);

  const refreshCart = useCallback(async () => {
    if (!user || user.role !== "patient") {
      setSummary(EMPTY);
      return;
    }
    try {
      const { data } = await api.get("/cart/summary/");
      setSummary(data);
    } catch {
      /* ignore - navbar badge only */
    }
  }, [user]);

  useEffect(() => {
    refreshCart();
  }, [refreshCart]);

  const addToCart = async (medicineId, quantity = 1) => {
    await api.post("/cart/", { medicine_id: medicineId, quantity });
    await refreshCart();
  };

  return <CartContext.Provider value={{ summary, refreshCart, addToCart }}>{children}</CartContext.Provider>;
}

export function useCart() {
  return useContext(CartContext);
}
