import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import api, { errorMessage } from "../api.js";
import { useAuth } from "../context/AuthContext.jsx";
import Icon from "./Icon.jsx";
import { useToast } from "./Toast.jsx";

// type is "doctor" or "hospital"
export default function FollowButton({ type, id, initialFollowing = false, initialCount = 0 }) {
  const { user } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [following, setFollowing] = useState(initialFollowing);
  const [count, setCount] = useState(initialCount);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setFollowing(initialFollowing);
    setCount(initialCount);
  }, [initialFollowing, initialCount]);

  const toggle = async () => {
    if (!user) {
      navigate("/login", { state: { from: location.pathname } });
      return;
    }
    setBusy(true);
    try {
      const { data } = await api.post("/follows/toggle/", { [type]: id });
      setFollowing(data.following);
      setCount(data.follower_count);
      toast(data.following ? `You're now following this ${type}` : `Unfollowed`);
    } catch (err) {
      toast(errorMessage(err), "error");
    } finally {
      setBusy(false);
    }
  };

  return (
    <button
      type="button"
      className={`btn btn-sm follow-btn ${following ? "following" : ""}`}
      onClick={toggle}
      disabled={busy}
      aria-pressed={following}
    >
      <Icon name={following ? "check" : "heart"} size={16} stroke={2} />
      {following ? "Following" : "Follow"}
      <span className="follow-count">{count}</span>
    </button>
  );
}
