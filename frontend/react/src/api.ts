export type Row = Record<string, unknown>;
export type Role = "admin" | "reviewer" | "auditor" | "agent";
export type Principal = { id: string; role: Role };

export function object(value: unknown): Row {
  return value !== null && typeof value === "object" ? value as Row : {};
}

export function rows(value: unknown): Row[] {
  return Array.isArray(value) ? value.map(object) : [];
}

export function value(input: unknown): string {
  if (input === null || input === undefined || input === "") return "—";
  return typeof input === "object" ? JSON.stringify(input) : String(input);
}

export async function request<T>(credential: string, route: string, body?: unknown): Promise<T> {
  const response = await fetch(route, {
    method: body === undefined ? "GET" : "POST",
    headers: { Authorization: "Bearer " + credential, "Content-Type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const message = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = object(message).detail;
    throw new Error(typeof detail === "string" ? detail : "Request failed (" + response.status + ")");
  }
  return message as T;
}

export function download(file: string, output: unknown) {
  const url = URL.createObjectURL(new Blob([JSON.stringify(output, null, 2)], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = file;
  link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
