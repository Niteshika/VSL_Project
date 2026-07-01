/**
 * API proxy — forwards the SSE stream from FastAPI to the browser.
 * Keeps the backend URL server-side.
 */

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

export async function POST(request) {
  const body = await request.json()

  if (!body.productDescription?.trim()) {
    return Response.json(
      { error: "Product description is required." },
      { status: 400 }
    )
  }

  try {
    const upstream = await fetch(`${API_URL}/generate/stream`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ product_description: body.productDescription }),
    })

    if (!upstream.ok) {
      const error = await upstream.json().catch(() => ({ detail: "Pipeline failed." }))
      return Response.json({ error: error.detail }, { status: upstream.status })
    }

    // Forward the SSE stream directly to the browser
    return new Response(upstream.body, {
      headers: {
        "Content-Type": "text/event-stream",
        "Cache-Control": "no-cache",
        "Connection": "keep-alive",
      },
    })
  } catch {
    return Response.json(
      { error: "Could not reach the pipeline API. Make sure FastAPI is running on port 8000." },
      { status: 503 }
    )
  }
}
