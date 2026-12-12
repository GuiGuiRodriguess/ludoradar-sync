import json
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
import requests
from bs4 import BeautifulSoup

BRT = timezone(timedelta(hours=-3))
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}

OUT_OF_STOCK_PATTERNS = [
    r"\besgotado\b",
    r"produto\s+indispon[ií]vel",
    r"encontra-se\s+indispon[ií]vel",
    r"n[aã]o\s+est[aá]\s+mais\s+dispon[ií]vel",
    r"disponibilidade:\s*sem\s+estoque",
    r"acabou\s+nosso\s+estoque",
    r"avise-me\s+quando\s+(chegar|estiver\s+dispon[ií]vel)",
    r"n[aã]o\s+dispon[ií]vel",
]

TARGETS = [
    {
        "id": "a-tripulacao-mar-profundo",
        "min_price": 60.0,
        "stores": [
            {"name": "Fácil Shopping", "url": "https://www.facilshopping.com.br/produtos/a-tripulacao-missao-no-mar-profundo-devir-g8osy/"},
            {"name": "Caixinha Boardgames", "url": "https://www.caixinhaboardgames.com.br/produtos/a-tripulacao-missao-no-mar-profundo/"},
        ],
    },
    {
        "id": "heat-pedal-to-the-metal",
        "min_price": 280.0,
        "stores": [
            {"name": "Bravo Jogos", "url": "https://bravojogos.com.br/jogos-de-tabuleiro-e-cardgames/jogo-heat-pedal-to-the-metal-p"},
            {"name": "Playeasy", "url": "https://www.playeasy.com.br/heat-pedal-to-the-metal"},
        ],
    },
    {
        "id": "clank-catacombs",
        "min_price": 280.0,
        "stores": [
            {"name": "Cangaia Jogos", "url": "https://www.cangaiajogos.com.br/clank-catacombs"},
            {"name": "Meca dos Jogos", "url": "https://www.mecadosjogos.com.br/clank-catacombs-p674"},
        ],
    },
    {
        "id": "ra-precisamente",
        "min_price": 120.0,
        "stores": [
            {"name": "Caixinha Boardgames", "url": "https://www.caixinhaboardgames.com.br/produtos/ra-de-reiner-knizia/"},
            {"name": "Taverna Real", "url": "https://www.tavernareal.com/tabuleiro/ra-board-game"},
        ],
    },
    {
        "id": "lotr-sina-da-sociedade",
        "min_price": 280.0,
        "stores": [
            {"name": "Asmodee Brasil", "url": "https://www.asmodee.com.br/o-senhor-dos-aneis-sina-da-sociedade-pandemic-system/produto/PAN721"},
            {"name": "Caldeirão Jogos", "url": "https://www.caldeiraojogos.com.br/produtos/o-senhor-dos-aneis-sina-da-sociedade/"},
            {"name": "Masmorra", "url": "https://www.masmorra.com.br/produtos/pan721"},
        ],
    },
    {
        "id": "seti-devir",
        "min_price": 400.0,
        "stores": [
            {"name": "Playeasy", "url": "https://www.playeasy.com.br/seti"},
            {"name": "Metrópole Games", "url": "https://www.metropolegames.com.br/seti-pt"},
            {"name": "Caixinha Boardgames", "url": "https://www.caixinhaboardgames.com.br/produtos/seti-busca-por-inteligencia-extraterrestre/"},
        ],
    },
    {
        "id": "wingspan-grok",
        "min_price": 280.0,
        "stores": [
            {"name": "Grok Games", "url": "https://loja.grokgames.com.br/wingspan"},
            {"name": "Ri Happy", "url": "https://www.rihappy.com.br/jogo-de-tabuleiro-wingspan-grok-games/p"},
        ],
    },
]


def parse_brl(val: str) -> float:
    return float(val.replace(".", "").replace(",", "."))


def extract_structured_price(soup: BeautifulSoup, min_price: float):
    for prop in ["product:price:amount", "og:price:amount"]:
        tag = soup.find("meta", attrs={"property": prop}) or soup.find("meta", attrs={"name": prop})
        if tag and tag.get("content"):
            try:
                p = float(str(tag["content"]).replace(",", "."))
                if min_price <= p <= 2500.0:
                    return p
            except ValueError:
                pass

    for script in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(script.string or "")
            items = data if isinstance(data, list) else [data]
            for obj in items:
                if isinstance(obj, dict) and obj.get("@type") in ("Product", ["Product"]):
                    offers = obj.get("offers")
                    if isinstance(offers, list):
                        offers = offers[0] if offers else {}
                    if isinstance(offers, dict) and offers.get("price"):
                        p = float(str(offers["price"]).replace(",", "."))
                        if min_price <= p <= 2500.0:
                            return p
        except Exception:
            continue
    return None


def check_store(url: str, min_price: float):
    try:
        r = requests.get(url, headers=HEADERS, timeout=20)
        if r.status_code != 200:
            return None
        soup = BeautifulSoup(r.text, "html.parser")
        struct_price = extract_structured_price(soup, min_price)

        for tag in soup(["script", "style", "noscript"]):
            tag.decompose()
        text = " ".join(soup.get_text(" ").split())

        for cutoff in ["Produtos relacionados", "Quem viu", "Aproveite e compre também", "Produtos visualizados"]:
            idx = text.lower().find(cutoff.lower())
            if idx != -1 and idx > 400:
                text = text[:idx]

        head = text[:5500]
        low = head.lower()
        is_oos = any(re.search(pat, low) for pat in OUT_OF_STOCK_PATTERNS)

        no_inst = re.sub(r"\d+\s*x\s*(?:de\s*)?R\$\s*[0-9]{1,4}(?:\.[0-9]{3})*,[0-9]{2}", "", head, flags=re.I)

        pix_match = re.search(
            r"R\$\s*([0-9]{2,4}(?:\.[0-9]{3})*,[0-9]{2})\s*(?:no\s+pix|com\s+pix|via\s+pix|[àa]\s+vista)",
            no_inst,
            re.I,
        )
        pix_price = parse_brl(pix_match.group(1)) if pix_match else None
        if pix_price is not None and pix_price < min_price:
            pix_price = None

        card_price = struct_price
        if card_price is None:
            prices = [parse_brl(m) for m in re.findall(r"R\$\s*([0-9]{2,4}(?:\.[0-9]{3})*,[0-9]{2})", no_inst)]
            prices = [p for p in prices if min_price <= p <= 2500.0]
            card_price = prices[0] if prices else None

        if pix_price is None and card_price is not None:
            pct_match = re.search(r"(\d{1,2})\s*%\s*(?:off|de\s+desconto)?\s*(?:no\s+pix|com\s+pix|via\s+pix|pagando\s+com\s+pix)", no_inst, re.I)
            if pct_match:
                pct = int(pct_match.group(1))
                if 1 <= pct <= 25:
                    pix_price = round(card_price * (1 - pct / 100.0), 2)
            else:
                pix_price = card_price

        if card_price is None:
            card_price = pix_price

        return {
            "in_stock": not is_oos and pix_price is not None,
            "pix": pix_price,
            "card": card_price,
        }
    except Exception:
        return None


def main():
    base_path = Path("precos.json")
    existing = json.loads(base_path.read_text(encoding="utf-8")) if base_path.exists() else {"games": [], "coupons": []}
    existing_map = {g["id"]: g for g in existing.get("games", []) if "id" in g}

    updated_games = []
    for target in TARGETS:
        gid = target["id"]
        min_price = target["min_price"]
        best_in_stock = None
        fallback_store = target["stores"][0]

        for st in target["stores"]:
            res = check_store(st["url"], min_price)
            if res and res["in_stock"]:
                if best_in_stock is None or res["pix"] < best_in_stock["currentPricePix"]:
                    best_in_stock = {
                        "id": gid,
                        "currentPricePix": round(res["pix"], 2),
                        "currentPriceCard": round(res["card"] or res["pix"], 2),
                        "stockStatus": "in_stock",
                        "stockLabel": "Em estoque (verificado online)",
                        "storeName": st["name"],
                        "storeUrl": st["url"],
                    }

        if best_in_stock:
            updated_games.append(best_in_stock)
        else:
            prev = existing_map.get(gid, {})
            updated_games.append({
                "id": gid,
                "currentPricePix": prev.get("currentPricePix", 0),
                "currentPriceCard": prev.get("currentPriceCard", 0),
                "stockStatus": "out_of_stock",
                "stockLabel": "Esgotado nas lojas monitoradas",
                "storeName": f"{fallback_store['name']} (Esgotado)",
                "storeUrl": fallback_store["url"],
            })

    overrides_path = Path("manual_overrides.json")
    coupons = existing.get("coupons", [])
    if overrides_path.exists():
        try:
            ov = json.loads(overrides_path.read_text(encoding="utf-8"))
            if isinstance(ov.get("coupons"), list) and ov["coupons"]:
                coupons = ov["coupons"]
            ov_games = {g["id"]: g for g in ov.get("games", []) if "id" in g}
            final_games = []
            seen = set()
            for g in updated_games:
                gid = g["id"]
                seen.add(gid)
                if gid in ov_games:
                    og = ov_games[gid]
                    if og.get("stockStatus") == "in_stock" and (
                        g["stockStatus"] != "in_stock" or (og.get("currentPricePix", 99999) < g.get("currentPricePix", 99999))
                    ):
                        final_games.append(og)
                    else:
                        final_games.append(g)
                else:
                    final_games.append(g)
            for gid, og in ov_games.items():
                if gid not in seen:
                    final_games.append(og)
            updated_games = final_games
        except Exception as e:
            print("Aviso ao ler manual_overrides.json:", e)

    now_brt = datetime.now(BRT).strftime("%d/%m/%Y %H:%M (Nuvem)")
    payload = {
        "updatedAt": now_brt,
        "games": updated_games,
        "coupons": coupons,
    }
    base_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("precos.json atualizado em", now_brt)


if __name__ == "__main__":
    main()
