# Fundamental Quality Screener

A full-stack stock screening dashboard that scores S&P 500 companies across 5 fundamental dimensions. Users can adjust weights interactively to re-rank stocks in real time.

## Scoring Dimensions

| Dimension | Default Weight | Metrics |
|-----------|---------------|---------|
| Capital Efficiency | 25% | ROIC (10yr avg), ROE (10yr avg), ROIC vs WACC spread |
| Cash Flow Quality | 25% | FCF Yield, FCF/Net Income ratio, Capex/OCF |
| Balance Sheet Strength | 20% | Debt/Equity, Interest Coverage, Current Ratio |
| Earnings Predictability | 20% | EPS growth consistency, Revenue growth stability, Net margin trend |
| Valuation Discipline | 10% | FCF Yield, EV/EBITDA, P/E vs historical avg |

## Prerequisites

- Python 3.10+
- Node.js 18+
- A free Financial Modeling Prep (FMP) API key

## Getting Your FMP API Key

1. Go to [https://financialmodelingprep.com/developer](https://financialmodelingprep.com/developer)
2. Sign up for a free account
3. Navigate to your dashboard to find your API key
4. The free tier allows 250 requests/day — enough for this app

## Setup

### 1. Clone and configure environment

```bash
cd fundamental-screener/backend
cp .env.example .env
```

Edit `.env` and paste your FMP API key:

```
FMP_API_KEY=your_actual_api_key_here
```

### 2. Backend setup

```bash
cd fundamental-screener/backend
pip install -r requirements.txt
```

### 3. Frontend setup

```bash
cd fundamental-screener/frontend
npm install
```

## Running the App

Open two terminal windows:

**Terminal 1 — Backend (port 8000):**

```bash
cd fundamental-screener/backend
uvicorn main:app --reload
```

**Terminal 2 — Frontend (port 5173):**

```bash
cd fundamental-screener/frontend
npm run dev
```

Then open [http://localhost:5173](http://localhost:5173) in your browser.

## First Run

On the first startup, the backend will fetch data from yfinance and FMP for all 50 tickers. This may take a few minutes. The data is cached locally in `backend/cache.json` and will only re-fetch if the cache is older than 24 hours.

To force a refresh, click the "Refresh Data" button in the UI or call `GET http://localhost:8000/api/refresh`.

## API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /api/universe` | List of tickers with names and sectors |
| `GET /api/scores?w1=25&w2=25&w3=20&w4=20&w5=10` | Ranked scores with custom weights |
| `GET /api/stock/{ticker}` | Full detail for a single stock |
| `GET /api/refresh` | Force re-fetch all data |

## Tech Stack

- **Frontend:** React (Vite), Recharts, Tailwind CSS
- **Backend:** Python FastAPI
- **Data:** yfinance + Financial Modeling Prep API
