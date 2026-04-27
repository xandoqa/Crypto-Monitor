"""
Monitor de Criptomoedas com Alertas
Stack: httpx + tabulate
"""
import httpx, time
from dataclasses import dataclass
from typing import List, Optional, Dict
from datetime import datetime
from tabulate import tabulate

@dataclass
class Asset:
    symbol: str
    alert_above: Optional[float] = None
    alert_below: Optional[float] = None

@dataclass
class Quote:
    symbol: str; price: float; change_pct: float; volume: float; time: str

class CryptoMonitor:
    def __init__(self):
        self.watchlist: List[Asset] = []

    def watch(self, symbol: str, above: float = None, below: float = None):
        self.watchlist.append(Asset(symbol.lower(), above, below))
        return self

    def fetch(self) -> List[Quote]:
        ids = ",".join(a.symbol for a in self.watchlist)
        try:
            r = httpx.get("https://api.coingecko.com/api/v3/simple/price",
                params={"ids": ids, "vs_currencies": "usd",
                        "include_24hr_change": "true", "include_24hr_vol": "true"},
                timeout=10, headers={"Accept": "application/json"})
            data = r.json()
            return [Quote(k.upper(), v.get("usd",0), v.get("usd_24h_change",0),
                          v.get("usd_24h_vol",0), datetime.now().strftime("%H:%M:%S"))
                    for k, v in data.items()]
        except Exception as e:
            print(f"Erro: {e}"); return []

    def check_alerts(self, q: Quote):
        asset = next((a for a in self.watchlist if a.symbol == q.symbol.lower()), None)
        if not asset: return
        if asset.alert_above and q.price > asset.alert_above:
            print(f"🚀 ALERTA: {q.symbol} > ${asset.alert_above:,.0f} (atual: ${q.price:,.2f})")
        if asset.alert_below and q.price < asset.alert_below:
            print(f"⚠️  ALERTA: {q.symbol} < ${asset.alert_below:,.0f} (atual: ${q.price:,.2f})")

    def run(self, interval=30, rounds=3):
        for i in range(rounds):
            quotes = self.fetch()
            if not quotes: continue
            print(f"\n[{datetime.now().strftime('%H:%M:%S')}] Atualização #{i+1}")
            rows = []
            for q in quotes:
                self.check_alerts(q)
                trend = "📈" if q.change_pct > 0 else "📉"
                rows.append([q.symbol, f"${q.price:,.2f}", f"{trend} {q.change_pct:+.2f}%",
                              f"${q.volume:,.0f}"])
            print(tabulate(rows, headers=["Ativo","Preço USD","24h","Volume"], tablefmt="rounded_outline"))
            if i < rounds-1: time.sleep(interval)

if __name__ == "__main__":
    CryptoMonitor() \
        .watch("bitcoin", above=100000, below=50000) \
        .watch("ethereum", above=5000, below=2000) \
        .watch("solana", below=50) \
        .run(interval=15, rounds=2)
