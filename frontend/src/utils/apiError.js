/**
 * Reads the backend's consistent error envelope
 * (apps/core/exceptions.py: {success, error: {code, message, details}})
 * so every form/page handles API errors the same way instead of each one
 * poking at error.response.data differently.
 */
export function getApiErrorMessage(error, fallback = "Something went wrong. Please try again.") {
  return error?.response?.data?.error?.message || fallback;
}

/** Field-level validation errors, e.g. {"phone": ["..."]}, or null. */
export function getApiFieldErrors(error) {
  const details = error?.response?.data?.error?.details;
  if (!details || typeof details !== "object") return null;
  return details;
}
