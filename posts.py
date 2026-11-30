"""Registry of post types. Each builder returns (images, caption).

Every post type uses the premium branded template (premium.py): gradient
background, gold glow, logo badges, cards, icons and page numbers.

Add a new post type by writing a build_* function and registering it in
POST_TYPES. Daily/extra workflows pick a type by name or by weekday."""
from datetime import date
from typing import Callable, Dict, List, Tuple

from PIL import Image

import os
from datetime import date as _date

import compliance
import config
import content
import evergreen
import festival
import funds
import library
import market_data
import news
import premium

HASHTAGS = " ".join(content.HASHTAGS)


def _footer_caption(extra_tags: str = "") -> str:
    tags = HASHTAGS + (" " + extra_tags if extra_tags else "")
    return (f"\nFollow {config.BRAND_HANDLE} for simple, everyday money lessons. "
            f"More at {config.BRAND_WEBSITE}\n\n{config.DISCLAIMER}\n\n{tags}")


def _assemble(specs: List[Callable[[int, int], Image.Image]]) -> List[Image.Image]:
    total = len(specs)
    return [fn(i + 1, total) for i, fn in enumerate(specs)]


# --- Daily recap (the anchor post) ---------------------------------------
def build_recap() -> Tuple[List[Image.Image], str]:
    import tips
    snap = market_data.get_snapshot()
    tip = tips.tip_for_today()
    specs = [
        lambda p, t: premium.cover("MARKET RECAP", ["Daily market", "recap"],
                                   snap.date_ist, t, hero="chart_up"),
        lambda p, t: premium.rows("Where markets closed", snap.indices, p, t),
    ]
    if snap.gainers:
        specs.append(lambda p, t: premium.rows("Top gainers", snap.gainers, p, t))
    if snap.losers:
        specs.append(lambda p, t: premium.rows("Top losers", snap.losers, p, t))
    specs.append(lambda p, t: premium.section("Tip of the day",
                                              [(tip[0], tip[1], "bulb")], p, t))
    specs.append(lambda p, t: premium.outro(p, t))
    return _assemble(specs), content.build_caption(snap, tip)


# --- Global cues (pre-market / morning) ----------------------------------
def build_global() -> Tuple[List[Image.Image], str]:
    date_str = market_data.today_ist()
    cues = market_data.get_quotes(market_data.GLOBAL_CUES)
    extras = market_data.get_quotes(market_data.COMMODITIES_FX)
    specs = [lambda p, t: premium.cover("GLOBAL CUES", ["Global", "cues"],
                                        f"Good morning  |  {date_str}", t, hero="globe")]
    if cues:
        specs.append(lambda p, t: premium.rows("Overnight global markets", cues, p, t))
    if extras:
        specs.append(lambda p, t: premium.rows("Commodities, FX & crypto", extras, p, t))
    specs.append(lambda p, t: premium.outro(p, t))

    lines = [f"Global cues \U0001F30F  |  {date_str}", ""]
    for q in cues:
        arrow = "\U0001F7E2" if q.is_up else "\U0001F534"
        lines.append(f"{arrow} {q.name}: {q.change_pct:+.2f}%")
    return _assemble(specs), "\n".join(lines) + _footer_caption("#premarket #globalmarkets")


# --- News roundup ---------------------------------------------------------
def build_news() -> Tuple[List[Image.Image], str]:
    date_str = market_data.today_ist()
    heads = news.get_headlines(limit=4)
    specs = [lambda p, t: premium.cover("MARKET NEWS", ["Today in", "markets"],
                                        date_str, t, hero="newspaper")]
    if heads:
        items = [(h.title, h.source) for h in heads]
        specs.append(lambda p, t: premium.list_slide("Top headlines", items, p, t))
    specs.append(lambda p, t: premium.outro(p, t))

    cap_lines = [f"Today's market headlines \U0001F4F0  |  {date_str}", ""]
    for h in heads:
        cap_lines.append(f"• {h.title} — {h.source}")
    cap_lines.append("\n(Headlines aggregated from public sources; tap through to "
                     "each outlet for the full story.)")
    return _assemble(specs), "\n".join(cap_lines) + _footer_caption("#marketnews #businessnews")


# --- Quiz (with reveal) ---------------------------------------------------
def build_quiz() -> Tuple[List[Image.Image], str]:
    q = _fresh("quiz", library.QUIZZES, lambda x: x["q"], lambda x: x["q"])
    opts = q["options"]
    letters = ["A", "B", "C", "D"]
    opt_cards = [(f"{letters[i]}.  {o}", "") for i, o in enumerate(opts)]
    opt_lines = [f"{letters[i]}.  {o}" for i, o in enumerate(opts)]
    ans = letters[q["answer"]]
    specs = [
        lambda p, t: premium.cover("QUIZ TIME", ["Test", "yourself"],
                                   "Swipe to reveal the answer", t, hero="question"),
        lambda p, t: premium.text_block("Question", q["q"],
                                        "Comment your answer before you swipe!", p, t),
        lambda p, t: premium.section("Pick one", opt_cards, p, t),
        lambda p, t: premium.text_block("Answer", f"{ans}. {opts[q['answer']]}",
                                        q["why"], p, t),
        lambda p, t: premium.outro(p, t),
    ]
    caption = (f"\U0001F9E0 Market quiz!\n\n{q['q']}\n\n" + "\n".join(opt_lines)
               + "\n\nComment your guess \U0001F447 (answer on the last slide)"
               + _footer_caption("#financequiz #investingbasics"))
    return _assemble(specs), caption


# --- Jargon buster / term of the day -------------------------------------
def build_term() -> Tuple[List[Image.Image], str]:
    tm = _fresh("term", library.TERMS, lambda x: x["term"], lambda x: x["term"])
    num = len(history.titles("term")) + 1
    specs = [
        lambda p, t: premium.cover(f"FINANCE WORD #{num}", ["Jargon", "buster"],
                                   tm["term"], t, hero="book"),
        lambda p, t: premium.text_block("What it means", tm["term"], tm["def"],
                                        p, t, body_size=48),
        lambda p, t: premium.text_block("Example", tm["term"], tm["eg"],
                                        p, t, body_size=46),
        lambda p, t: premium.outro(p, t),
    ]
    caption = (f"\U0001F4D8 Finance Word #{num}: {tm['term']}\n\n{tm['def']}\n\n"
               f"Example: {tm['eg']}\n\nSave this for later \U0001F516"
               + _footer_caption("#investing101 #financeeducation"))
    return _assemble(specs), caption


# --- This or That (engagement) -------------------------------------------
def build_thisorthat() -> Tuple[List[Image.Image], str]:
    to = _fresh("thisorthat", library.THIS_OR_THAT, _pair_key,
                lambda x: f"{x['a']} or {x['b']}")
    specs = [
        lambda p, t: premium.cover("THIS OR THAT", ["This", "or that?"],
                                   to["context"], t, hero="scale"),
        lambda p, t: premium.versus(to["a"], to["b"], p, t),
        lambda p, t: premium.text_block("Your call", f"{to['a']} or {to['b']}?",
                                        "There's no single right answer — it depends "
                                        "on your goals, horizon and risk comfort. Tell "
                                        "us your pick and why below.", p, t, body_size=44),
        lambda p, t: premium.outro(p, t),
    ]
    caption = (f"\U0001F914 This or that: {to['a']} or {to['b']}?\n\n{to['context']}\n\n"
               f"Drop your pick in the comments \U0001F447"
               + _footer_caption("#thisorthat #personalfinance"))
    return _assemble(specs), caption


# --- Mutual funds 101 -----------------------------------------------------
def build_mutualfunds() -> Tuple[List[Image.Image], str]:
    specs = [
        lambda p, t: premium.cover("MUTUAL FUNDS 101", ["Mutual funds,", "explained"],
                                   "The 2-minute beginner's guide", t, hero="bar_chart"),
        lambda p, t: premium.section("What is a mutual fund?", [
            ("The idea", "It pools money from many investors, and a professional "
             "manager invests it in a basket of stocks, bonds or both.", "bulb"),
            ("Why people use them", "Instant diversification and professional "
             "management — even with a small ₹500 monthly SIP.", "grid"),
        ], p, t),
        lambda p, t: premium.section("The main types", [
            ("Equity funds", "Mostly stocks — higher growth, bigger swings.", "chart_up"),
            ("Debt funds", "Bonds / fixed income — steadier, lower risk.", "shield"),
            ("Hybrid funds", "A blend of equity + debt for balance.", "scale"),
            ("Index funds & ETFs", "Track an index like Nifty 50 at very low cost.",
             "bar_chart"),
        ], p, t),
        lambda p, t: premium.section("Key terms to know", [
            ("NAV", "Net Asset Value — the per-unit price of the fund.", "rupee"),
            ("Expense ratio", "The fund's annual fee. Lower is better.", "percent"),
            ("AUM", "Assets Under Management — total money in the fund.", "coins"),
            ("Exit load", "A small fee if you redeem too early.", "warning"),
        ], p, t),
        lambda p, t: premium.section("How to start", [
            ("1. Set your goal", "Know your time horizon and risk comfort first.",
             "target"),
            ("2. Pick a fund type", "Match it to the goal — equity for long-term "
             "growth, debt for stability.", "grid"),
            ("3. Start an SIP", "Automate a fixed monthly amount and stay consistent.",
             "calendar"),
        ], p, t),
        lambda p, t: premium.outro(p, t),
    ]
    caption = (
        "\U0001F4B0 Mutual Funds 101 — the 2-minute beginner's guide\n\n"
        "A mutual fund pools money from many investors and a professional manager "
        "invests it in a basket of stocks and/or bonds — giving you instant "
        "diversification, even with a small SIP.\n\n"
        "Types: \U0001F4C8 Equity (growth) • \U0001F3E6 Debt (stability) • "
        "⚖️ Hybrid (both) • \U0001F4CA Index/ETF (low-cost)\n\n"
        "Key terms: NAV, expense ratio, AUM, exit load.\n\n"
        "Save this for later \U0001F516 and follow for a beginner-friendly money "
        "tip every day."
        + _footer_caption("#mutualfunds #sip #mutualfundssahihai #investing101")
    )
    return _assemble(specs), caption


# --- REITs & InvITs 101 ---------------------------------------------------
def build_reitinvit() -> Tuple[List[Image.Image], str]:
    specs = [
        lambda p, t: premium.cover("REITs & INVITS", ["REITs & InvITs,", "explained"],
                                   "Invest in real estate & infrastructure", t,
                                   hero="building"),
        lambda p, t: premium.section("What are they?", [
            ("REIT", "Real Estate Investment Trust — pools money to own rent-earning "
             "property like malls, offices and warehouses.", "building"),
            ("InvIT", "Infrastructure Investment Trust — owns income assets like "
             "highways, power transmission lines and pipelines.", "road"),
        ], p, t),
        lambda p, t: premium.section("How they work", [
            ("Listed & tradable", "Both list on the exchange and trade like shares.",
             "chart_up"),
            ("You own units", "You buy 'units' — each is a small slice of the trust.",
             "pie"),
            ("Income pass-through", "They pay out most of their income to unitholders.",
             "coins"),
        ], p, t),
        lambda p, t: premium.section("Why people consider them", [
            ("Regular income", "Distributions can offer a steady payout stream.",
             "coins"),
            ("Diversification", "Exposure beyond just stocks and bonds.", "grid"),
            ("Access + liquidity", "Own a share of big assets with a small amount.",
             "check"),
        ], p, t),
        lambda p, t: premium.section("Know the risks", [
            ("Rate sensitive", "Prices often dip when interest rates rise.", "percent"),
            ("Market swings", "Unit prices move with the market, not just the assets.",
             "chart_down"),
            ("Concentration", "Returns depend on a limited set of assets.", "target"),
        ], p, t),
        lambda p, t: premium.section("Key terms", [
            ("Unit", "One tradable slice of the trust.", "pie"),
            ("DPU", "Distribution Per Unit — income paid per unit.", "coins"),
            ("Yield", "Annual distribution as a % of the unit price.", "percent"),
        ], p, t),
        lambda p, t: premium.outro(p, t),
    ]
    caption = (
        "\U0001F3E2 REITs & InvITs, explained\n\n"
        "Want a slice of real estate or infrastructure without buying a whole "
        "building or highway? That's what these trusts let you do:\n\n"
        "\U0001F3EC REIT — owns rent-earning property (malls, offices, warehouses)\n"
        "\U0001F6E3️ InvIT — owns income infrastructure (roads, power lines, pipelines)\n\n"
        "Both list on the exchange, you buy 'units', and they pass most of their "
        "income back to you as regular distributions.\n\n"
        "Remember: unit prices swing with the market and are sensitive to interest "
        "rates. Save this \U0001F516 and follow for more."
        + _footer_caption("#reit #invit #realestate #passiveincome #investing101")
    )
    return _assemble(specs), caption


# --- SIP + how to choose a fund (no specific recommendations) -------------
def build_sip() -> Tuple[List[Image.Image], str]:
    specs = [
        lambda p, t: premium.cover("SIP EXPLAINED", ["The power", "of SIP"],
                                   "Small amounts, big habits", t, hero="piggy"),
        lambda p, t: premium.section("What is an SIP?", [
            ("The idea", "A Systematic Investment Plan invests a fixed amount "
             "automatically at regular intervals — say ₹1,000 every month.", "calendar"),
            ("Why it works", "You invest through ups and downs, so you never have "
             "to time the market.", "chart_up"),
        ], p, t),
        lambda p, t: premium.section("Two superpowers", [
            ("Rupee-cost averaging", "You buy more units when prices are low and "
             "fewer when high, smoothing your average cost.", "swap"),
            ("Compounding", "Returns start earning their own returns — the longer "
             "you stay, the bigger the snowball.", "snowball"),
        ], p, t),
        lambda p, t: premium.section("How to choose a fund", [
            ("Match the goal", "Long-term wealth: equity funds. Short-term needs: "
             "debt funds.", "target"),
            ("Prefer low cost", "A lower expense ratio keeps more returns with you; "
             "index funds are cheap.", "percent"),
            ("Check consistency", "Look at long-term track record and risk — not just "
             "last year's return.", "check"),
        ], p, t),
        lambda p, t: premium.section("Common mistakes", [
            ("Stopping in a dip", "Dips are when SIPs buy cheap — pausing defeats "
             "the purpose.", "warning"),
            ("Chasing last year's winner", "Past returns don't guarantee future ones.",
             "chart_down"),
            ("No goal or horizon", "Invest with a clear purpose and time frame.",
             "target"),
        ], p, t),
        lambda p, t: premium.text_block("Bottom line", "Start small, stay consistent",
                                        "Even ₹500 a month — started early and left to "
                                        "compound — can grow into a meaningful corpus "
                                        "over the years. Consistency beats timing.", p, t),
        lambda p, t: premium.outro(p, t),
    ]
    caption = (
        "\U0001F4C8 The power of SIP\n\n"
        "A Systematic Investment Plan invests a fixed amount automatically every "
        "month — so you build wealth on autopilot without trying to time the "
        "market.\n\n"
        "Why it works: rupee-cost averaging (buy more when cheap) + compounding "
        "(returns earning returns).\n\n"
        "How to choose a fund (we don't recommend specific schemes): match it to "
        "your goal, prefer a low expense ratio, and check long-term consistency — "
        "not last year's chart.\n\n"
        "Save this \U0001F516 and start small. Even ₹500/month adds up."
        + _footer_caption("#sip #mutualfunds #compounding #investing101 #wealthbuilding")
    )
    return _assemble(specs), caption


# --- IPOs open now (static snapshot — NOT for rotation; data goes stale) --
# Snapshot captured 24 Aug 2026 from public sources (Groww). IPO details change
# daily, so regenerate/replace this data before reusing. Not in EXTRA_ROTATION.
def build_ipo() -> Tuple[List[Image.Image], str]:
    as_of = "24 Aug 2026"
    ipos = [
        ("Tempsens Instruments", "₹285–300", "closes 24 Aug"),
        ("Augmont Enterprises", "₹750–788", "closes 25 Aug"),
        ("Skyways Air Services", "₹131–138", "closes 27 Aug"),
        ("Symbiotec Pharmalab", "₹938–988", "closes 27 Aug"),
        ("Hy-tech Engineers", "₹50–53", "closes 27 Aug"),
        ("Annu Projects", "₹94–99", "25–28 Aug"),
    ]

    def _cards(chunk):
        return [(name, f"Price band {band}  •  {when}", "rupee") for name, band, when in chunk]

    specs = [
        lambda p, t: premium.cover("IPO WATCH", ["IPOs open", "this week"],
                                   f"As of {as_of} — verify before you apply", t,
                                   hero="rupee"),
        lambda p, t: premium.section("Open for subscription", _cards(ipos[:3]), p, t),
        lambda p, t: premium.section("Open for subscription", _cards(ipos[3:]), p, t),
        lambda p, t: premium.section("Before you apply, check", [
            ("The business & financials", "Read the RHP — revenue, profit, debt. Is it "
             "actually profitable?", "book"),
            ("Valuation", "Compare its P/E to already-listed peers. Cheap or pricey?",
             "percent"),
            ("Why they're raising money", "Growth/expansion is healthier than only "
             "repaying debt or a promoter exit.", "target"),
            ("Ignore the GMP hype", "Grey-market premium is unofficial and "
             "speculative — not a reason to apply.", "warning"),
        ], p, t),
        lambda p, t: premium.outro(p, t),
    ]

    ipo_lines = [f"• {name} — {band} ({when})" for name, band, when in ipos]
    caption = (
        f"\U0001F514 IPOs open this week (as of {as_of})\n\n"
        + "\n".join(ipo_lines)
        + "\n\nBefore you apply, look past the hype:\n"
        "\U0001F4D8 Read the RHP — revenue, profit, debt\n"
        "\U0001F4CA Check valuation vs listed peers\n"
        "\U0001F3AF See why they're raising money\n"
        "⚠️ Grey-market premium (GMP) is unofficial & speculative — not a signal\n\n"
        "This is not a recommendation to apply. Always verify lot size, IPO type "
        "(mainboard/SME) and full details on your broker or the NSE/BSE site, and "
        "read the RHP."
        + _footer_caption("#ipo #ipowatch #stockmarket #sharemarket #investing")
    )
    return _assemble(specs), caption


def build_iponews() -> Tuple[List[Image.Image], str]:
    """IPO/NSE news post built from REAL live headlines (never fabricated),
    rendered on the Pexels photo template (render.py slide helpers)."""
    import render
    # IPO-themed Pexels background for this post's slides.
    render._BG_QUERY = "stock exchange trading floor finance"
    render._BG_MEMO.clear()

    today = _date.today().strftime("%d %b %Y")
    KW = ("ipo", "nse", "listing", "listed", "debut", "subscri", "gmp",
          "grey market", "share sale", "public offer")
    heads = [h for h in news.get_headlines(limit=40)
             if any(k in h.title.lower() for k in KW)][:6]

    slides = [
        render.title_slide("IPO Watch", ["NSE IPO &", "IPO buzz"],
                           f"{today}  ·  the headlines + how to read an IPO"),
    ]
    if heads:
        slides.append(render.bullets_slide(
            "In the news", [h.title for h in heads[:3]],
            tags=[h.source for h in heads[:3]]))
        if len(heads) > 3:
            slides.append(render.bullets_slide(
                "More IPO news", [h.title for h in heads[3:6]],
                tags=[h.source for h in heads[3:6]]))
    # Evergreen, factual checklist — not advice to apply.
    slides.append(render.bullets_slide("Before you apply, check", [
        "Read the RHP — revenue, profit, debt. Is it actually profitable?",
        "Compare its P/E to already-listed peers — cheap or pricey?",
        "Why are they raising money? Growth beats only debt-repay / promoter exit.",
        "Ignore the GMP hype — grey-market premium is unofficial & speculative.",
    ], numbered=True))
    slides.append(render.outro_slide())

    news_lines = "\n".join(f"• {h.title} — {h.source}" for h in heads) or \
        "• Check the NSE/BSE IPO pages for the latest issues."
    caption = (
        f"\U0001F514 IPO watch — NSE IPO & the latest issues ({today})\n\n"
        + news_lines
        + "\n\nBefore you apply, look past the hype:\n"
        "\U0001F4D8 Read the RHP — revenue, profit, debt\n"
        "\U0001F4CA Check valuation vs listed peers\n"
        "\U0001F3AF See why they're raising money\n"
        "⚠️ GMP (grey-market premium) is unofficial & speculative — not a signal\n\n"
        "Headlines are from public news sources (see the outlet named). This is "
        "not a recommendation to apply. Always verify lot size, IPO type "
        "(mainboard/SME) and full details on your broker or the NSE/BSE site, and "
        "read the RHP."
        + _footer_caption("#ipo #nseipo #ipowatch #stockmarket #sharemarket #investing")
    )
    return slides, caption


# --- Per-company IPO deep-dives (static snapshots; real figures) ----------
# Figures captured 24 Aug 2026 from public IPO pages (Groww). Verify the RHP
# before reusing — IPO data is time-sensitive. Not in EXTRA_ROTATION.
def _ipo_detail(kicker, title_lines, subtitle, hero, biz_body,
                snapshot, financials, metrics, notes, caption):
    specs = [
        lambda p, t: premium.cover(kicker, title_lines, subtitle, t, hero=hero),
        lambda p, t: premium.section("IPO snapshot", snapshot, p, t),
        lambda p, t: premium.text_block("The business", "What they do", biz_body, p, t),
        lambda p, t: premium.section("Financials", financials, p, t),
        lambda p, t: premium.section("Key metrics", metrics, p, t),
        lambda p, t: premium.section("Worth noting", notes, p, t),
        lambda p, t: premium.outro(p, t),
    ]
    return _assemble(specs), caption


def build_tempsens() -> Tuple[List[Image.Image], str]:
    return _ipo_detail(
        "IPO DETAILS", ["Tempsens", "Instruments"],
        "Temperature sensors & cables  •  ₹285–300", "chart_up",
        "A thermal-engineering company making temperature-sensing solutions, "
        "electrical heating products and specialised cables — across 15 "
        "manufacturing units globally.",
        [   # snapshot
            ("Price band", "₹285 – ₹300 per share", "rupee"),
            ("Lot size", "50 shares (min ₹14,250)", "coins"),
            ("Issue size", "₹650 crore", "bar_chart"),
            ("Dates", "20–24 Aug  •  lists ~28 Aug", "calendar"),
        ],
        [   # financials
            ("Revenue", "₹274.8 Cr (FY24) to ₹444.9 Cr (FY26)", "chart_up"),
            ("Net profit (PAT)", "₹40.9 Cr (FY24) to ₹71.1 Cr (FY26)", "coins"),
            ("Growth", "Revenue +62% and PAT +74% over two years", "target"),
        ],
        [   # metrics
            ("Profitability", "EBITDA margin 24.8%  •  PAT margin 15.6%", "percent"),
            ("Returns", "ROE 13.5%  •  ROCE 21.6%  •  RoNW 13.6%", "target"),
            ("Per share", "EPS ₹8.81  •  NAV ₹61.66  •  D/E 0.15", "book"),
            ("Valuation", "~34x P/E at ₹300 (pre-IPO EPS)", "percent"),
        ],
        [   # notes
            ("Use of funds", "Proceeds fund capex (₹18 Cr), debt repayment (₹55 Cr) "
             "and general corporate purposes.", "target"),
            ("Do your own check", "Compare the P/E with listed peers and read the RHP.",
             "book"),
            ("Not a recommendation", "Factual info only — not advice. GMP is unofficial.",
             "warning"),
        ],
        (
            "\U0001F50D Tempsens Instruments IPO — the details\n\n"
            "What they do: temperature-sensing solutions, electrical heating and "
            "specialised cables across 15 global plants.\n\n"
            "\U0001F4CB Price band ₹285–300 • Lot 50 • Issue ₹650 Cr • Open 20–24 Aug\n\n"
            "\U0001F4C8 Financials (₹ Cr): Revenue 274.8 → 378.5 → 444.9 (FY24-26); "
            "PAT 40.9 → 62.6 → 71.1. That's ~62% revenue and ~74% profit growth in two "
            "years.\n\n"
            "Key metrics: EBITDA margin 24.8%, PAT margin 15.6%, ROCE 21.6%, D/E 0.15, "
            "EPS ₹8.81 → ~34x P/E at the upper band.\n\n"
            "This is factual info, not a recommendation. Read the RHP and verify on your "
            "broker before applying. GMP is unofficial & speculative."
            + _footer_caption("#ipo #tempsens #ipowatch #stockmarket #investing")
        ),
    )


def build_augmont() -> Tuple[List[Image.Image], str]:
    return _ipo_detail(
        "IPO DETAILS", ["Augmont", "Enterprises"],
        "Integrated gold & silver platform  •  ₹750–788", "coins",
        "An integrated gold & silver player — refining, bullion trading, digital "
        "gold/silver, jewellery manufacturing and gold-backed financial services.",
        [
            ("Price band", "₹750 – ₹788 per share", "rupee"),
            ("Lot size", "19 shares (min ₹14,250)", "coins"),
            ("Issue size", "₹825 crore (fresh + OFS)", "bar_chart"),
            ("Dates", "21–25 Aug  •  lists ~31 Aug", "calendar"),
        ],
        [
            ("Revenue", "₹34,921 Cr (FY24) to ₹94,186 Cr (FY26)", "chart_up"),
            ("Net profit (PAT)", "₹76 Cr (FY24) to ₹348 Cr (FY26)", "coins"),
            ("Growth", "Revenue ~2.7x and PAT ~4.6x in two years", "target"),
        ],
        [
            ("Profitability", "Wafer-thin PAT margin ~0.4% (typical of bullion)",
             "percent"),
            ("Returns", "ROE 51%  •  ROCE 40%  •  RoNW 49.5%", "target"),
            ("Per share", "EPS ₹41.71  •  NAV ₹111  •  D/E 0.01", "book"),
            ("Valuation", "~19x P/E at ₹788 (pre-IPO EPS)", "percent"),
        ],
        [
            ("Use of funds", "₹465 Cr of fresh proceeds earmarked for working capital.",
             "target"),
            ("Worth noting", "Massive revenue but very thin margins — normal for gold "
             "bullion trading. Look at absolute profit and returns.", "warning"),
            ("Not a recommendation", "Factual info only — read the RHP. GMP is unofficial.",
             "book"),
        ],
        (
            "\U0001F50D Augmont Enterprises IPO — the details\n\n"
            "What they do: an integrated gold & silver platform — refining, bullion "
            "trading, digital gold, jewellery and gold-backed finance.\n\n"
            "\U0001F4CB Price band ₹750–788 • Lot 19 • Issue ₹825 Cr (fresh + OFS) • "
            "Open 21–25 Aug\n\n"
            "\U0001F4C8 Financials (₹ Cr): Revenue 34,921 → 94,186; PAT 76 → 348 "
            "(FY24 to FY26) — roughly 2.7x revenue and 4.6x profit.\n\n"
            "Key metrics: ROE 51%, ROCE 40%, D/E 0.01, EPS ₹41.71 → ~19x P/E at the "
            "upper band. Note the very thin ~0.4% PAT margin, normal for bullion "
            "trading.\n\n"
            "This is factual info, not a recommendation. Read the RHP and verify before "
            "applying. GMP is unofficial & speculative."
            + _footer_caption("#ipo #augmont #gold #ipowatch #stockmarket")
        ),
    )


# --- SIP vs no-SIP comparison (illustrative, popular carousel format) -----
def build_sipcompare() -> Tuple[List[Image.Image], str]:
    specs = [
        lambda p, t: premium.cover("SIP vs NO SIP", ["₹5,000 a month,", "20 years later"],
                                   "Two friends. One habit. A huge gap.", t,
                                   hero="snowball"),
        lambda p, t: premium.section("Meet the two friends", [
            ("Riya — invests", "Puts ₹5,000 into an SIP every single month.", "check"),
            ("Aman — doesn't", "Spends the same ₹5,000 each month.", "warning"),
        ], p, t),
        lambda p, t: premium.section("After 20 years*", [
            ("Riya's corpus", "~₹50 lakh — from just ₹12 lakh invested", "coins"),
            ("Aman's corpus", "₹0 — the money was spent", "warning"),
            ("The fine print", "*Illustrative at 12% p.a. assumed. Returns vary and "
             "are not guaranteed.", "book"),
        ], p, t),
        lambda p, t: premium.section("Why the gap?", [
            ("Compounding", "Returns earn their own returns — the snowball grows "
             "fastest in the later years.", "snowball"),
            ("Consistency", "Investing every month, through ups and downs, beats "
             "trying to time the market.", "calendar"),
            ("Time", "The earlier you start, the more the maths works for you.",
             "target"),
        ], p, t),
        lambda p, t: premium.section("Starting early matters", [
            ("Start at 25", "₹5,000/mo for 20 yrs: ~₹50 lakh*", "chart_up"),
            ("Start at 35", "Same SIP for only 10 yrs: ~₹11.6 lakh*", "chart_down"),
        ], p, t),
        lambda p, t: premium.text_block("Bottom line", "The best time was yesterday",
                                        "The next best time is today. Even ₹500 a "
                                        "month, started now and left to compound, "
                                        "beats waiting for the 'perfect' moment.", p, t),
        lambda p, t: premium.outro(p, t),
    ]
    caption = (
        "\U0001F4B8 ₹5,000 a month. 20 years. Two very different endings.\n\n"
        "Riya invests ₹5,000 every month in an SIP. Aman spends the same amount.\n\n"
        "After 20 years (illustrative, at an assumed 12% p.a.):\n"
        "\U0001F7E2 Riya: ~₹50 lakh — from just ₹12 lakh actually invested\n"
        "\U0001F534 Aman: ₹0 — it was spent\n\n"
        "The magic isn't luck — it's compounding + consistency + time. And starting "
        "late costs a lot: the same SIP begun 10 years later grows to only ~₹11.6 "
        "lakh.\n\n"
        "The best time to start was yesterday. The next best is today. \U0001F449 Tag "
        "a friend who keeps saying “I'll start next month.”\n\n"
        "Note: figures are illustrative at an assumed 12% annual return — actual "
        "returns vary and are not guaranteed."
        + _footer_caption("#sip #compounding #mutualfunds #investing101 #wealthbuilding")
    )
    return _assemble(specs), caption


# --- Fund in Focus (informational; live returns + snapshot holdings) ------
def build_fundfocus() -> Tuple[List[Image.Image], str]:
    # FUND_INDEX env overrides the day-based pick (lets you target a fund).
    env_idx = os.getenv("FUND_INDEX", "")
    idx = int(env_idx) if env_idx.strip().lstrip("-").isdigit() else \
        _date.today().timetuple().tm_yday
    f = funds.FUNDS[idx % len(funds.FUNDS)]
    s = funds.get_fund_stats(f["code"]) or {}

    def r(key):
        v = s.get(key)
        return f"{v:+.1f}%" if isinstance(v, (int, float)) else "—"

    nav = f"₹{s['nav']:.2f} ({s['date']})" if s.get("nav") else "see factsheet"
    category = s.get("category", "Equity fund")
    ret_icon = "chart_up" if isinstance(s.get("r3"), (int, float)) and s["r3"] >= 0 else "chart_down"

    specs = [
        lambda p, t: premium.cover("FUND IN FOCUS", f["title_lines"],
                                   f"{category}  •  the facts", t, hero="bar_chart"),
        lambda p, t: premium.section("Snapshot", [
            ("Category", category, "grid"),
            ("NAV (direct-growth)", nav, "rupee"),
            ("Fund size (AUM)", f["aum"], "coins"),
            ("Expense ratio", f["expense"], "percent"),
        ], p, t),
        lambda p, t: premium.section("Returns (annualised, direct)", [
            ("1-year", r("r1"), ret_icon),
            ("3-year", f"{r('r3')} p.a.", "chart_up"),
            ("5-year", f"{r('r5')} p.a.", "chart_up"),
            ("Remember", "Past performance does not predict future returns.", "warning"),
        ], p, t),
        lambda p, t: premium.list_slide(f"Top holdings  ({f['as_of']})",
                                        [(name, pct) for name, pct in f["holdings"]], p, t),
        lambda p, t: premium.text_block("Read the fine print", "Information, not advice",
                                        "This is factual information, not a recommendation "
                                        "to buy. Holdings change monthly — always check the "
                                        "latest factsheet and your goals before investing.",
                                        p, t),
        lambda p, t: premium.outro(p, t),
    ]
    hold = " • ".join(f"{n} {p}" for n, p in f["holdings"])
    caption = (
        f"\U0001F4CA Fund in focus: {f['short']} ({category})\n\n"
        f"NAV: {nav}\nAUM: {f['aum']}  |  Expense ratio: {f['expense']}\n\n"
        f"Annualised returns (direct plan): 1Y {r('r1')} • 3Y {r('r3')} • 5Y {r('r5')}\n\n"
        f"Top holdings ({f['as_of']}): {hold}\n\n"
        "ℹ️ This is information, not a recommendation to buy. Past performance "
        "doesn't predict future returns; holdings change monthly. Do your own research or "
        "consult a SEBI-registered adviser."
        + _footer_caption("#mutualfunds #investing #sip #personalfinance #mutualfundsindia")
    )
    return _assemble(specs), caption


# --- Photo-backed money-wisdom quote (Pexels; gradient fallback) ----------
def build_photoquote() -> Tuple[List[Image.Image], str]:
    from festival import QUOTES
    from datetime import date
    lines = QUOTES[date.today().timetuple().tm_yday % len(QUOTES)][0]
    quote = " ".join(lines)
    caption = (
        f"\U0001F4AD {quote}\n\n"
        "A little reminder to keep building good money habits.\n\n"
        f"Follow {config.BRAND_HANDLE} for a daily dose. {config.BRAND_WEBSITE}\n\n"
        "#moneywisdom #investing #personalfinance #wealthbuilding #motivation "
        "#tantedinvestments"
    )
    return [festival.build_photoquote()], caption


# --- Festival greeting: Janmashtami (single-image poster) -----------------
def build_janmashtami() -> Tuple[List[Image.Image], str]:
    caption = (
        "\U0001FA94 Happy Janmashtami! \U0001F499\n\n"
        "On Lord Krishna's birthday, may his flute bring harmony and his wisdom "
        "bring clarity to every choice you make — in life and in money.\n\n"
        "Warm wishes from all of us at Tanted Investments. \U0001F64F\n\n"
        f"{config.BRAND_HANDLE}  •  {config.BRAND_WEBSITE}\n\n"
        "#happyjanmashtami #janmashtami #krishna #janmashtami2026 #festival "
        "#tantedinvestments #india"
    )
    return [festival.build_janmashtami()], caption


# --- Meet Tara, the website AI advisor (product promo) --------------------
def build_tara() -> Tuple[List[Image.Image], str]:
    specs = [
        lambda p, t: premium.cover("MEET TARA", ["Your AI", "advisor"],
                                   "Chat. Get a personalized plan. Free.", t,
                                   hero="chat"),
        lambda p, t: premium.section("What Tara does", [
            ("Plain-language chat", "Answer a few quick questions in your own words "
             "— no long forms.", "chat"),
            ("A personalized plan", "Get a comprehensive financial plan built around "
             "your goals.", "target"),
        ], p, t),
        lambda p, t: premium.section("Ask Tara about", [
            ("Retirement", "“Plan for retirement”", "piggy"),
            ("Your investments", "“Review my investments”", "chart_up"),
            ("Getting started", "“I'm just getting started”", "bulb"),
            ("Saving on taxes", "“Save on taxes”", "percent"),
        ], p, t),
        lambda p, t: premium.section("Why you'll like it", [
            ("No long forms", "Just a quick, friendly chat.", "check"),
            ("Personalized", "Guidance tailored to your goals.", "target"),
            ("Private", "Your answers are used only to generate your plan.", "shield"),
        ], p, t),
        lambda p, t: premium.text_block("Try it now", "Chat with Tara",
                                        "Head to tantedinvestments.com/ai-advisor "
                                        "(link in bio). It takes just a couple of "
                                        "minutes — and it's free.", p, t),
        lambda p, t: premium.outro(p, t),
    ]
    caption = (
        "\U0001F916 Meet Tara — your AI financial advisor\n\n"
        "Building a financial plan usually means long forms and jargon. Tara makes "
        "it a conversation: answer a few quick questions in plain language and get "
        "a comprehensive, personalized plan.\n\n"
        "Ask her things like:\n"
        "• “Plan for retirement”\n"
        "• “Review my investments”\n"
        "• “I'm just getting started”\n"
        "• “Save on taxes”\n\n"
        "\U0001F510 Private — your answers are used only to generate your plan.\n\n"
        "\U0001F449 Try it free: tantedinvestments.com/ai-advisor (link in bio)\n\n"
        "Note: Tara is an AI assistant, not a human advisor."
        + _footer_caption("#aiadvisor #fintech #financialplanning #personalfinance")
    )
    return _assemble(specs), caption


# ===========================================================================
# Evergreen save/share formats. Content comes from the hand-written library
# (evergreen.py / library.py) first; once every library item for a format has
# been posted, ai_writer.py writes a brand-new topic. history.py records what
# was posted so nothing repeats. Educational only: no named securities, no
# recommendations, hypothetical maths clearly labelled.
# ===========================================================================
import ai_writer
import history


class NoFreshContent(Exception):
    """No unused content left for this post type (library + AI exhausted)."""


# The item the current build used; posts.build() records it in history.
_CURRENT: Dict = {}
_HEADLINES: List[str] = []


def _headlines() -> List[str]:
    if not _HEADLINES:
        try:
            _HEADLINES.extend(h.title for h in news.get_headlines(limit=25))
        except Exception as exc:
            print(f"[warn] headlines unavailable: {exc}")
    return _HEADLINES


def _use(ptype: str, key: str, title: str, source: str) -> None:
    _CURRENT.clear()
    _CURRENT.update(type=ptype, key=key, title=title, source=source)


def _tuples(rows, fields):
    return [tuple(r[f] for f in fields) if isinstance(r, dict) else tuple(r)
            for r in rows]


def _fresh(ptype: str, items: list, keyfn, titlefn) -> Dict:
    """First unused library item, else a new AI-written one."""
    for it in items:
        if not history.is_used(keyfn(it)):
            _use(ptype, keyfn(it), titlefn(it), "library")
            return dict(it)
    d = ai_writer.generate(ptype, headlines=_headlines())
    if d:
        _use(ptype, d["key"], titlefn(d), "ai")
        return d
    raise NoFreshContent(ptype)


def _title_key(it) -> str:
    return " ".join(it["title"])


_ILLUSTRATIVE = ("Illustration only: assumes a constant {r}% yearly return. Real "
                 "returns vary and can be negative. Not a promise of returns.")


def _inr(x: float) -> str:
    """Indian-style rupee formatting with lakh / crore shorthand."""
    if x >= 1e7:
        return f"₹{x / 1e7:.2f} Cr"
    if x >= 1e5:
        return f"₹{x / 1e5:.1f} L"
    return f"₹{int(round(x)):,}"


def _sip_fv(monthly: float, years: int, annual_pct: float, step_up_pct: float = 0) -> float:
    """Future value of a monthly SIP (paid at the start of each month)."""
    r = annual_pct / 100 / 12
    fv, amt = 0.0, monthly
    for m in range(years * 12):
        if m and m % 12 == 0:
            amt *= 1 + step_up_pct / 100
        fv = (fv + amt) * (1 + r)
    return fv


def _list_post(kicker, title_lines, sub, heading, items, caption_head, tags,
               icon="check", hero="check"):
    items = _tuples(items, ("a", "b"))
    half = (len(items) + 1) // 2
    pages = [items[:half], items[half:]] if len(items) > 4 else [items]
    specs = [lambda p, t: premium.cover(kicker, title_lines, sub, t, hero=hero)]
    for chunk in pages:
        specs.append(lambda p, t, c=chunk: premium.section(
            heading, [(a, b, icon) for a, b in c], p, t))
    specs.append(lambda p, t: premium.outro(p, t))
    body = "\n".join(f"✅ {a} — {b}" for a, b in items)
    caption = (f"{caption_head}\n\n{body}\n\nSave this for later \U0001F516 and send it "
               f"to someone who needs it." + _footer_caption(tags))
    return _assemble(specs), caption


def build_checklist() -> Tuple[List[Image.Image], str]:
    c = _fresh("checklist", evergreen.CHECKLISTS, _title_key, _title_key)
    premium.set_topic(c["topic"])
    return _list_post(c.get("kicker", "CHECKLIST"), c["title"], c["sub"], "The checklist",
                      c["items"], "\U0001F4CB " + " ".join(c["title"]),
                      "#checklist #moneytips")


def build_myths() -> Tuple[List[Image.Image], str]:
    m = _fresh("myths", evergreen.MYTHS, _title_key, _title_key)
    premium.set_topic(m["topic"])
    kicker = m.get("kicker", "MONEY MYTHS")
    return _list_post(kicker, m["title"], m["sub"],
                      "Myth vs reality" if kicker == "MONEY MYTHS" else "The mistakes",
                      m["items"], "\U0001F6AB " + " ".join(m["title"]),
                      "#moneymyths #investingtips", icon="warning", hero="warning")


def build_ipoguide() -> Tuple[List[Image.Image], str]:
    g = _fresh("ipoguide", evergreen.IPO_GUIDES, _title_key, _title_key)
    premium.set_topic(g["topic"])
    return _list_post("IPO 101", g["title"], g["sub"], g.get("heading", "How it works"),
                      g["items"], "\U0001F4C8 " + " ".join(g["title"])
                      + "\n\nThis explains the process only. It is not a view on any IPO.",
                      "#ipo #ipo101 #investingbasics", icon="check", hero="building")


def build_explainer() -> Tuple[List[Image.Image], str]:
    e = _fresh("explainer", evergreen.EXPLAINERS, _title_key, _title_key)
    premium.set_topic(e["topic"])
    you = _tuples(e["you"], ("a", "b", "icon"))
    specs = [
        lambda p, t: premium.cover("WHAT IT MEANS", e["title"],
                                   "Explained in 60 seconds", t, hero="newspaper"),
        lambda p, t: premium.text_block("The basics", f"When {e['event']}", e["what"],
                                        p, t, body_size=44),
        lambda p, t: premium.section("What it means for you", list(you), p, t),
        lambda p, t: premium.text_block("Your move", "One thing to check",
                                        e["tip"], p, t, body_size=46),
        lambda p, t: premium.outro(p, t),
    ]
    body = "\n".join(f"• {a}: {b}" for a, b, _ in you)
    caption = (f"\U0001F4F0 {' '.join(e['title'])}\n\n{e['what']}\n\nWhat it means for "
               f"you:\n{body}\n\n\U0001F449 {e['tip']}\n\nSend this to someone who "
               f"should know." + _footer_caption("#economyexplained #moneynews"))
    return _assemble(specs), caption


def _pair_key(it) -> str:
    return " vs ".join(sorted([it["a"].lower(), it["b"].lower()]))


def build_compare() -> Tuple[List[Image.Image], str]:
    c = _fresh("compare", evergreen.COMPARISONS, _pair_key, _title_key)
    premium.set_topic(c["topic"])
    rows = _tuples(c["rows"], ("aspect", "va", "vb"))
    specs = [
        lambda p, t: premium.cover("COMPARE", c["title"], "Side by side, no jargon",
                                   t, hero="scale"),
        lambda p, t: premium.versus(c["a"], c["b"], p, t),
        lambda p, t: premium.compare_slide(c["a"], c["b"], rows[:2], p, t),
        lambda p, t: premium.compare_slide(c["a"], c["b"], rows[2:], p, t),
        lambda p, t: premium.text_block("Bottom line", "It depends on you", c["take"],
                                        p, t, body_size=46),
        lambda p, t: premium.outro(p, t),
    ]
    body = "\n".join(f"• {asp}: {c['a']} — {va} | {c['b']} — {vb}"
                     for asp, va, vb in rows)
    caption = (f"⚖️ {c['a']} vs {c['b']}\n\n{body}\n\n{c['take']}\n\nWhich one do "
               f"you use? Comment below \U0001F447" + _footer_caption("#compare #personalfinance"))
    return _assemble(specs), caption


def _calc_variants():
    """Every distinct worked example, in a fixed order. Each has a unique key,
    so the calculation post never repeats (several hundred combinations)."""
    out = []
    for yrs in (20, 15, 25, 10, 30):
        for lo, hi in ((5000, 10000), (2000, 5000), (10000, 20000), (3000, 6000),
                       (1000, 3000), (15000, 25000)):
            out.append(("double", lo, hi, yrs))
    for amt in (5000, 2000, 10000, 3000, 1000, 15000):
        for delay in (5, 3, 10, 7):
            out.append(("delay", amt, delay, 25))
    for amt in (5000, 2000, 10000, 3000):
        for step in (10, 5, 15):
            for yrs in (20, 15, 25):
                out.append(("stepup", amt, step, yrs))
    for spend in (100000, 50000, 30000, 200000):
        for infl in (6, 5, 7):
            out.append(("inflation", spend, infl, 30))
    # Round-robin across the four kinds so consecutive calc posts differ.
    kinds = {}
    for v in out:
        kinds.setdefault(v[0], []).append(v)
    groups, mixed = list(kinds.values()), []
    for i in range(max(len(g) for g in groups)):
        mixed += [g[i] for g in groups if i < len(g)]
    return mixed


def build_calc() -> Tuple[List[Image.Image], str]:
    variants = [v for v in _calc_variants()
                if not history.is_used("calc:" + ":".join(map(str, v)))]
    if not variants:
        raise NoFreshContent("calc")
    kind, p1, p2, p3 = v = variants[0]
    R = 12
    note = _ILLUSTRATIVE.format(r=R)
    if kind == "double":
        premium.set_topic("coins growth plant savings")
        lo, hi, yrs = p1, p2, p3
        a, b = _sip_fv(lo, yrs, R), _sip_fv(hi, yrs, R)
        title = [f"{_inr(lo)} vs {_inr(hi)}", f"SIP, {yrs} years"]
        sub = "Same time, bigger habit"
        bars = [(f"{_inr(lo)}/mo", a, _inr(a)), (f"{_inr(hi)}/mo", b, _inr(b))]
        stat = ("THE DIFFERENCE", _inr(b - a), f"Extra wealth from {_inr(hi - lo)} more a month")
        insight = (f"You invest {_inr((hi - lo) * 12 * yrs)} more over {yrs} years, but "
                   f"the gap at the end is {_inr(b - a)}, because compounding works on "
                   f"every extra rupee.")
    elif kind == "delay":
        premium.set_topic("clock time money hourglass")
        amt, delay, start = p1, p2, p3
        a, b = _sip_fv(amt, 60 - start, R), _sip_fv(amt, 60 - start - delay, R)
        title = [f"What a {delay}-year", "delay costs you"]
        sub = f"{_inr(amt)} a month till age 60"
        bars = [(f"Start at {start}", a, _inr(a)),
                (f"Start at {start + delay}", b, _inr(b))]
        stat = ("COST OF WAITING", _inr(a - b), f"Lost by starting {delay} years later")
        insight = (f"Waiting {delay} years means only {_inr(amt * 12 * delay)} less "
                   f"invested, but about {_inr(a - b)} less at 60. The early years "
                   f"compound the longest.")
    elif kind == "stepup":
        premium.set_topic("stairs steps growth")
        amt, step, yrs = p1, p2, p3
        a, b = _sip_fv(amt, yrs, R), _sip_fv(amt, yrs, R, step_up_pct=step)
        title = ["Flat SIP vs", f"{step}% step-up"]
        sub = f"{_inr(amt)} a month for {yrs} years"
        bars = [(f"Flat {_inr(amt)}", a, _inr(a)), (f"{step}% step-up", b, _inr(b))]
        stat = ("THE STEP-UP EDGE", _inr(b - a), "Extra from raising the SIP every year")
        insight = (f"Raising the SIP by {step}% each year, in line with pay hikes, "
                   f"grows the final corpus to {_inr(b)} vs {_inr(a)}.")
    else:
        premium.set_topic("grocery shopping cart prices")
        spend, infl, horizon = p1, p2, p3
        note = (f"Illustration only: assumes a constant {infl}% yearly inflation. "
                f"Actual inflation varies.")
        vals = [(f"{y} yrs", spend * (1 + infl / 100) ** y) for y in (0, 10, 20, horizon)]
        title = [f"{_inr(spend)} expenses", "in the future"]
        sub = f"What {infl}% inflation does over time"
        bars = [("Today" if i == 0 else lbl, val, _inr(val))
                for i, (lbl, val) in enumerate(vals)]
        stat = (f"IN {horizon} YEARS", _inr(vals[-1][1]),
                f"Needed to buy what {_inr(spend)} buys today")
        insight = ("Plan goals in future rupees. A number that looks big today "
                   "may cover far less later.")
    _use("calc", "calc:" + ":".join(map(str, v)), " ".join(title), "computed")
    specs = [
        lambda p, t: premium.cover("DO THE MATHS", title, sub, t, hero="rupee"),
        lambda p, t: premium.bar_slide(" ".join(title), bars, note, p, t),
        lambda p, t: premium.stat_slide(stat[0], stat[1], stat[2], note, p, t),
        lambda p, t: premium.text_block("The takeaway", "Why this happens", insight,
                                        p, t, body_size=44),
        lambda p, t: premium.outro(p, t),
    ]
    lines = "\n".join(f"• {lbl}: {disp}" for lbl, _, disp in bars)
    caption = (f"\U0001F9EE {' '.join(title)}\n\n{lines}\n\n{insight}\n\n{note}\n\n"
               f"Save this and share it with a friend who keeps saying 'later' \U0001F516"
               + _footer_caption("#sip #compounding #moneymath"))
    return _assemble(specs), caption


def build_situation() -> Tuple[List[Image.Image], str]:
    s = _fresh("situation", evergreen.SITUATIONS, _title_key, _title_key)
    premium.set_topic(s["topic"])
    if s.get("kind", "steps") == "steps":
        return _list_post("REAL LIFE MONEY", s["title"], s["sub"], "The plan",
                          s["items"], "\U0001F4BC " + " ".join(s["title"]),
                          "#moneyhabits #personalfinance", icon="target", hero="target")
    sal = s["salary"]
    bars = [(name, sal * pct / 100, _inr(sal * pct / 100)) for name, pct, _ in s["split"]]
    cards = [(f"{name} · {pct}% · {_inr(sal * pct / 100)}", desc, ic)
             for (name, pct, desc), ic in zip(s["split"], ["building", "spark", "piggy"])]
    specs = [
        lambda p, t: premium.cover("REAL LIFE MONEY", s["title"], s["sub"], t, hero="pie"),
        lambda p, t: premium.bar_slide(f"{_inr(sal)} a month, split", bars,
                                       "A starting point, not a rule. Adjust for rent, "
                                       "city and dependants.", p, t),
        lambda p, t: premium.section("Where it goes", cards, p, t),
        lambda p, t: premium.outro(p, t),
    ]
    body = "\n".join(f"• {c[0]} — {c[1]}" for c in cards)
    caption = (f"\U0001F4B0 {' '.join(s['title'])}\n\n{body}\n\nTag a friend who just got "
               f"their first salary \U0001F447" + _footer_caption("#budgeting #503020rule"))
    return _assemble(specs), caption


# Index-level charts only (no individual securities). Each (index, last
# complete year, window) is used once.
_CHART_INDICES = [("^NSEI", "Nifty 50"), ("^BSESN", "Sensex"),
                  ("^NSEBANK", "Nifty Bank"), ("^CNXIT", "Nifty IT")]


def build_chart() -> Tuple[List[Image.Image], str]:
    """Calendar-year price returns of an Indian index, using only years that
    ended at least ~3 months ago (SEBI education carve-out)."""
    import yfinance as yf
    from datetime import timedelta
    cutoff = date.today() - timedelta(days=92)
    last_year = cutoff.year - 1 if cutoff < date(cutoff.year, 12, 31) else cutoff.year
    for window in (8, 6, 10):
        for ticker, name in _CHART_INDICES:
            key = f"chart:{ticker}:{last_year}:{window}"
            if history.is_used(key):
                continue
            try:
                hist = yf.Ticker(ticker).history(start=f"{last_year - window - 1}-12-01",
                                                 end=f"{last_year + 1}-01-05",
                                                 interval="1d")
            except Exception as exc:
                print(f"[warn] chart {ticker}: {exc}")
                continue
            if hist.empty:
                continue
            closes = hist["Close"].groupby(hist.index.year).last()
            years = [y for y in range(last_year - window + 1, last_year + 1)
                     if y in closes and y - 1 in closes]
            if len(years) < 5:
                continue
            _use("chart", key, f"{name}, year by year ({years[0]}-{years[-1]})", "data")
            return _chart_post(name, hist, closes, years)
    raise NoFreshContent("chart")


def _chart_post(name, hist, closes, years):
    premium.set_topic("stock market chart screen")
    rets = [(str(y), (closes[y] / closes[y - 1] - 1) * 100) for y in years]
    bars = [(y[2:] if len(rets) > 6 else y, r, f"{r:+.0f}%") for y, r in rets]
    worst = min(rets, key=lambda x: x[1])
    best = max(rets, key=lambda x: x[1])
    down = sum(1 for _, r in rets if r < 0)
    dd = {}
    for y in years:
        c = hist["Close"][hist.index.year == y]
        dd[y] = ((c / c.cummax()) - 1).min() * 100
    dd_year = min(dd, key=dd.get)
    src = (f"{name} calendar-year price returns (excl. dividends). Source: NSE/BSE via "
           "Yahoo Finance. Past performance doesn't guarantee future results.")
    if down:
        yearly = (f"The index ended lower in {down} of {len(rets)} years; the worst was "
                  f"{worst[0]} ({worst[1]:+.0f}%).")
    else:
        yearly = (f"Every one of these {len(rets)} years ended higher, but returns ranged "
                  f"from {worst[1]:+.0f}% ({worst[0]}) to {best[1]:+.0f}% ({best[0]}).")
    insight = (f"{yearly} Even so, in {dd_year} it fell about {abs(dd[dd_year]):.0f}% "
               f"from its high at one point. Short-term falls are normal; your time "
               f"horizon matters more than any single year.")
    specs = [
        lambda p, t: premium.cover("ONE CHART", [f"{name},", "year by year"],
                                   f"{rets[0][0]}–{rets[-1][0]}: the ups and downs", t,
                                   hero="bar_chart"),
        lambda p, t: premium.bar_slide(f"{name}: yearly returns", bars, src, p, t),
        lambda p, t: premium.text_block("What it shows", "Volatility is normal",
                                        insight, p, t, body_size=44),
        lambda p, t: premium.outro(p, t),
    ]
    lines = "\n".join(f"• {y}: {r:+.1f}%" for y, r in rets)
    caption = (f"\U0001F4CA {name}, year by year\n\n{lines}\n\n{insight}\n\n{src}"
               + _footer_caption("#longterminvesting #datastory #indianstockmarket"))
    return _assemble(specs), caption


POST_TYPES: Dict[str, Callable[[], Tuple[List[Image.Image], str]]] = {
    "checklist": build_checklist,
    "myths": build_myths,
    "explainer": build_explainer,
    "compare": build_compare,
    "calc": build_calc,
    "situation": build_situation,
    "chart": build_chart,
    "ipoguide": build_ipoguide,
    "tara": build_tara,
    "ipo": build_ipo,
    "iponews": build_iponews,
    "tempsens": build_tempsens,
    "augmont": build_augmont,
    "sipvsno": build_sipcompare,
    "janmashtami": build_janmashtami,
    "photoquote": build_photoquote,
    "fundfocus": build_fundfocus,
    "recap": build_recap,
    "global": build_global,
    "news": build_news,
    "quiz": build_quiz,
    "term": build_term,
    "thisorthat": build_thisorthat,
    "mutualfunds": build_mutualfunds,
    "reitinvit": build_reitinvit,
    "sip": build_sip,
}

# Second daily post: light engagement formats (quiz, jargon series, this-or-that).
EXTRA_ROTATION = {
    0: "quiz", 1: "term", 2: "thisorthat", 3: "quiz", 4: "term",
    5: "thisorthat", 6: "term",
}

# Main daily slot: evergreen save/share formats (see evergreen.py). Rotates by
# day-of-year. Live-headline types (news, iponews) and single-fund spotlights
# (fundfocus) are left out of rotation: they're closer to SEBI's line for an
# unregistered account. They can still be run manually by name.
DAILY_ROTATION = ["calc", "checklist", "compare", "myths", "explainer",
                  "situation", "chart", "ipoguide"]


# Pexels search query per post type: drives the cover photo and the photo
# panels/circles on inner slides (premium.py). Unlisted types use the default.
PHOTO_TOPICS = {
    "iponews": "stock exchange trading screen",
    "ipo": "stock market bull bell ringing",
    "news": "business newspaper finance",
    "global": "world map stock market",
    "mutualfunds": "investment growth savings plant coins",
    "fundfocus": "investment portfolio planning",
    "sip": "coins jar savings growth",
    "sipvsno": "piggy bank savings",
    "reitinvit": "modern office building real estate",
    "quiz": "student studying notebook bright",
    "term": "notebook study finance",
    "thisorthat": "decision choice two paths",
    "recap": "stock market chart screen",
    "augmont": "gold bars",
}
DEFAULT_PHOTO_TOPIC = "personal finance money india"


def _rotation(post_type: str) -> List[str]:
    """Candidate types in priority order. Auto slots start at today's type and
    fall through the rest of the rotation if a type has nothing fresh left."""
    if post_type == "auto-extra":
        days = [EXTRA_ROTATION[(date.today().weekday() + i) % 7] for i in range(7)]
        return list(dict.fromkeys(days))
    if post_type == "auto-daily":
        i = date.today().timetuple().tm_yday % len(DAILY_ROTATION)
        return DAILY_ROTATION[i:] + DAILY_ROTATION[:i]
    if post_type not in POST_TYPES:
        raise ValueError(f"Unknown post type: {post_type}. "
                         f"Choices: {', '.join(POST_TYPES)} or auto-extra / auto-daily")
    return [post_type]


def resolve_type(post_type: str) -> str:
    return _rotation(post_type)[0]


LAST_TYPE = {"type": None}


def build(post_type: str) -> Tuple[List[Image.Image], str]:
    """Build a post, record its topic in history, and return (images, caption).
    The concrete type used is in LAST_TYPE["type"]."""
    for resolved in _rotation(post_type):
        premium.set_topic(PHOTO_TOPICS.get(resolved, DEFAULT_PHOTO_TOPIC))
        _CURRENT.clear()
        try:
            images, caption = POST_TYPES[resolved]()
        except NoFreshContent:
            print(f"[info] no fresh content for {resolved}; trying next type")
            continue
        compliance.check(caption, f"{resolved} caption")
        if _CURRENT:
            history.record(resolved, _CURRENT["key"], _CURRENT["title"],
                           _CURRENT["source"])
            print(f"[info] topic: {_CURRENT['title']} ({_CURRENT['source']})")
        LAST_TYPE["type"] = resolved
        return images, caption
    raise NoFreshContent(f"nothing fresh left for {post_type}; add library content "
                         f"or set ANTHROPIC_API_KEY so new topics can be written")
