# MarketPulse AI dashboard

This Next.js app reads the local MarketPulse FastAPI instance and presents the overview, market news, agent workflow, intelligence reports and architecture. The app uses saved evidence and calls the existing backend for collection and inference. See the [three-terminal startup instructions](../README.md#run-the-english-dashboard).

From this directory, use PowerShell and Node.js 22.18 or newer.

```powershell
npm.cmd ci
$env:NEXT_PUBLIC_API_URL = 'http://127.0.0.1:8000'
$env:NEXT_TELEMETRY_DISABLED = '1'
npm.cmd run dev -- --hostname 127.0.0.1 --port 3000
```

Open `http://localhost:3000`. Use `npm.cmd run typecheck`, `npm.cmd run lint`, `npm.cmd test`, and `npm.cmd run build` for verification. Run `npm.cmd run start -- --hostname 127.0.0.1 --port 3000` after building to serve production output.

`app/` contains the five routes. `components/` contains shared rendering and two generated shadcn/ui components. `lib/api.ts` describes the consumed FastAPI contracts and performs the HTTP requests. [Code reading order](../docs/ORDRE_LECTURE_CODE.md)
