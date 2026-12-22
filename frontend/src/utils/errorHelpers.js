export function extractApiError(err, fallback = "Something went wrong. Please try again.") {
  if (!err) return fallback;
  if (!err.response || err.response.status >= 500) {
    return "Backend or database is not connected. Verify FastAPI and database are running.";
  }

  const detail = err.response?.data?.detail;
  if (typeof detail === "string" && detail.trim()) {
    return detail;
  }
  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((item) => {
        if (typeof item === "string") return item;
        const field = Array.isArray(item?.loc) ? item.loc[item.loc.length - 1] : null;
        const msg = item?.msg || "Invalid input";
        return field ? `${String(field)}: ${msg}` : msg;
      })
      .join(" • ");
  }
  if (detail && typeof detail === "object") {
    return detail.message || JSON.stringify(detail);
  }
  return fallback;
}
