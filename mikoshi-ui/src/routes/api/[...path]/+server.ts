import { error } from '@sveltejs/kit';
import type { RequestHandler } from './$types';

export const config = {
    bodySizeLimit: Infinity
};

const BACKEND_URL = 'http://mikoshi-backend:8000';

async function proxy(request: Request, path: string) {
    const url = `${BACKEND_URL}/api/${path}`;
    
    // Create new headers
    const headers = new Headers(request.headers);
    headers.delete('host');
    headers.delete('connection');
    // Content-Length is managed by the fetch client
    headers.delete('content-length');

    try {
        // Read body only for methods that typically have bodies
        const body = (request.method === 'POST' || request.method === 'PUT' || request.method === 'PATCH')
            ? await request.arrayBuffer()
            : undefined;

        const response = await fetch(url, {
            method: request.method,
            headers,
            body,
            // @ts-ignore - duplex is needed for some node environments with streaming bodies, safe to include
            duplex: 'half'
        });

        return new Response(response.body, {
            status: response.status,
            statusText: response.statusText,
            headers: response.headers
        });
    } catch (e) {
        console.error('Proxy Error:', e);
        return new Response(JSON.stringify({ detail: 'Proxy Error: Could not connect to backend service.' }), {
            status: 502,
            headers: { 'Content-Type': 'application/json' }
        });
    }
}

export const GET: RequestHandler = ({ request, params }) => proxy(request, params.path);
export const POST: RequestHandler = ({ request, params }) => proxy(request, params.path);
export const PUT: RequestHandler = ({ request, params }) => proxy(request, params.path);
export const DELETE: RequestHandler = ({ request, params }) => proxy(request, params.path);
