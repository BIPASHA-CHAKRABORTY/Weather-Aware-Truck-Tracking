import axios from "axios";

const client = axios.create({
  baseURL: `${(import.meta.env.VITE_API_BASE_URL || "").replace(/\/$/, "")}/api`,
  timeout: 150000,
});

export class ApiError extends Error {
  constructor(message, fields = {}) {
    super(message);
    this.fields = fields;
  }
}

async function request(config) {
  try {
    return (await client.request(config)).data;
  } catch (error) {
    if (axios.isCancel(error)) throw error;
    const body = error.response?.data?.error;
    if (body) throw new ApiError(body.message, body.fields);
    if (error.code === "ECONNABORTED") throw new ApiError("The request took too long. Please try again.");
    if (error.response) throw new ApiError(`The server returned an error (HTTP ${error.response.status}).`);
    throw new ApiError("Cannot reach the WeatherRoute server. Check your connection and that the backend is running.");
  }
}

export const getStatus = () => request({ url: "/status/", timeout: 60000 });
export const geocode = (q, signal) => request({ url: "/geocode/", params: { q }, signal });
export const analyzeRoutes = (payload) => request({ method: "post", url: "/routes/analyze/", data: payload });
export const getForecast = (routeId) => request({ url: `/routes/${routeId}/forecast/` });
