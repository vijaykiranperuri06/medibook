import { Link } from "react-router-dom";
import Icon from "../components/Icon.jsx";

export default function NotFound() {
  return (
    <div className="container page narrow">
      <div className="card empty-state">
        <span className="empty-badge">
          <Icon name="search" size={30} />
        </span>
        <h2>Page not found</h2>
        <p className="muted">The page you're looking for doesn't exist.</p>
        <Link to="/" className="btn btn-primary">
          Go home
        </Link>
      </div>
    </div>
  );
}
