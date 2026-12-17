import { Readable } from "node:stream";
import type { ReadableStream as NodeReadableStream } from "node:stream/web";
import type { NextApiRequest, NextApiResponse } from "next";

const apiBase = process.env.EXTERNAL_API_BASE_URL ?? "http://localhost:8000";

export const sseHandler = async (req: NextApiRequest, res: NextApiResponse) => {
  const session_id = req.query.sessionId as string;
  const backendUrl = `${apiBase}/sse?session_id=${encodeURIComponent(session_id || "")}`;

  try {
    const controller = new AbortController();

    const backendRes = await fetch(backendUrl, {
      headers: { Accept: "text/event-stream" },
      signal: controller.signal,
    });

    if (!backendRes.body) {
      res.status(502).end("No response body from backend");
      return;
    }

    res.writeHead(200, {
      "Content-Type": "text/event-stream",
      "Cache-Control": "no-cache, no-transform",
      Connection: "keep-alive",
    });
    res.flushHeaders();

    const webStream = backendRes.body as unknown as NodeReadableStream;
    const nodeStream = Readable.fromWeb(webStream);

    nodeStream.on("error", (err) => {
      if (!controller.signal.aborted) {
        console.error("SSE stream error:", err);
      }
      res.end();
    });

    nodeStream.pipe(res);

    res.on("close", () => {
      console.log("Client disconnected");
      controller.abort();
      nodeStream.destroy();
      res.end();
    });
  } catch (err) {
    console.error("SSE proxy error:", err);
    res.status(500).end("SSE proxy error");
  }
};
