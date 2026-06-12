# frontend

Next.js 14 (App Router) + TypeScript + Tailwind. Skeleton: a dashboard that pings each service's
`/health`. The Sprint Board, Risk Dashboard, Chat, and Knowledge Base views are built on top of this.

## Run
```bash
npm install
npm run dev        # http://localhost:3000
npm run build      # production build (also what CI runs)
```

## Layout
```
app/
├── layout.tsx              # root layout
├── page.tsx                # dashboard
├── globals.css            # Tailwind entry
└── components/
    └── health-grid.tsx     # client-side service health checks
```
