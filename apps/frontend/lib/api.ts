export const GW="http://localhost:8000", H={"X-API-Key":"chronos-dev-key"};
export async function metrics(){const r=await fetch(`${GW}/api/v1/metrics`,{headers:H as any});return r.json()}
export async function events(){const r=await fetch(`${GW}/api/v1/events`,{headers:H as any});return r.json()}
export async function decisions(){const r=await fetch(`${GW}/api/v1/decisions`,{headers:H as any});return r.json()}