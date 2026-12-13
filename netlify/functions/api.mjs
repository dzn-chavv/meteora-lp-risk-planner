// Meteora LP Risk Planner, live demo proxy for Netlify.
// Read-only CoinGecko proxy. No wallet, no transactions, no profit claims.
// The API key lives only in the COINGECKO_API_KEY environment variable set
// in the Netlify dashboard. It is never sent to the browser and never
// committed to the repo.

const API_BASE = "https://pro-api.coingecko.com";
const DEXES = "meteora,meteora-damm-v2,meteora-dlmm-pro";
const ADDRESS_RE = /^[1-9A-HJ-NP-Za-km-z]{32,44}$/;

function json(status, payload) {
  return new Response(JSON.stringify(payload), {
    status,
    headers: {
      "content-type": "application/json",
      // Short shared cache so judge traffic does not burn API credits.
      "cache-control": "public, max-age=0, s-maxage=60",
    },
  });
}

async function fetchCoinGecko(path) {
  const fetched_at = new Date().toISOString();
  const key = (process.env.COINGECKO_API_KEY || "").trim();
  if (!key) {
    return json(503, {
      error:
        "COINGECKO_API_KEY is not set. Add it in the Netlify dashboard under Site configuration, Environment variables.",
      source: `CoinGecko ${path}`,
      fetched_at,
    });
  }
  let response;
  try {
    response = await fetch(API_BASE + path, {
      headers: { "x-cg-pro-api-key": key, accept: "application/json" },
    });
  } catch (err) {
    return json(502, {
      error: `Could not read CoinGecko (${err.name}). No data was invented to fill this gap.`,
      source: `CoinGecko ${path}`,
      fetched_at,
    });
  }
  if (!response.ok) {
    return json(response.status, {
      error: `CoinGecko returned HTTP ${response.status}. No data was invented to fill this gap.`,
      source: `CoinGecko ${path}`,
      fetched_at,
    });
  }
  const payload = await response.json();
  return json(200, { source: `CoinGecko ${path}`, fetched_at, data: payload });
}

export default async (request) => {
  if (request.method !== "GET") {
    return json(405, { error: "Read-only demo. GET only." });
  }
  const path = new URL(request.url).pathname;
  if (path === "/api/pools") {
    return fetchCoinGecko(
      "/api/v3/onchain/pools/megafilter?page=1&networks=solana" +
        `&dexes=${DEXES}&include=base_token,quote_token,dex`
    );
  }
  const match = path.match(/^\/api\/pool\/([^/]+)(\/ohlcv)?$/);
  if (match) {
    const address = match[1];
    if (!ADDRESS_RE.test(address)) {
      return json(400, { error: "Invalid Solana pool address." });
    }
    const upstream = match[2]
      ? `/api/v3/onchain/networks/solana/pools/${address}/ohlcv/day?aggregate=1&limit=7`
      : `/api/v3/onchain/networks/solana/pools/${address}?include=base_token,quote_token,dex`;
    return fetchCoinGecko(upstream);
  }
  return json(404, { error: "Unknown API route." });
};

export const config = { path: "/api/*" };
