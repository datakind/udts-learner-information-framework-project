import { Langfuse } from "langfuse";

let _langfuse: Langfuse | null = null;

export function getLangfuse(): Langfuse | null {
  if (_langfuse) return _langfuse;

  const secretKey = process.env.LANGFUSE_SECRET_KEY;
  const publicKey = process.env.LANGFUSE_PUBLIC_KEY;
  const baseUrl = process.env.LANGFUSE_HOST;

  if (!secretKey || !publicKey) return null;

  _langfuse = new Langfuse({
    secretKey,
    publicKey,
    baseUrl: baseUrl || "https://cloud.langfuse.com",
  });

  return _langfuse;
}
