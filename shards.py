"""Reduce posts to paragraphs that name a company or use market language, then split into balanced shards."""
import glob, json, pathlib, re, sys

CO = r"Nvidia|NVDA|AMD|Intel|TSMC|Samsung|Hynix|Micron|Broadcom|Marvell|Qualcomm|MediaTek|Apple|Google|Alphabet|Microsoft|Amazon|AWS|Meta\b|Facebook|Oracle|Tesla|CoreWeave|Nebius|ASML|Applied Materials|AMAT|Lam\b|LRCX|KLA|Tokyo Electron|TEL\b|Screen|Lasertec|Entegris|Onto|Camtek|BESI|Besi|ASMI|ASM |Hanmi|Disco|Advantest|Teradyne|Amkor|ASE\b|GlobalFoundries|Global Foundries|UMC|SMIC|Wolfspeed|Cree|Onsemi|ON Semi|STMicro|Infineon|NXP|Texas Instruments|Analog Devices|Microchip|Renesas|Arm\b|ARM|Synopsys|Cadence|Rambus|Astera|Credo|Coherent|Lumentum|Fabrinet|Innolight|Eoptolink|Arista|Cisco|Juniper|Ciena|Corning|Amphenol|Vertiv|Eaton|Schneider|GE Vernova|Bloom|Siemens|Super ?Micro|SMCI|Dell|HPE|Foxconn|Hon Hai|Quanta|Wiwynn|Wistron|Western Digital|Kioxia|SanDisk|Seagate|YMTC|CXMT|Monolithic Power|MPWR|Vicor|Alibaba|Tencent|Baidu|Huawei|Cambricon|Hygon|Cerebras|IBM|Iris Energy|IREN|Applied Digital|Core Scientific|Cipher|TeraWulf|Skyworks|Qorvo|Impinj|Semtech|MACOM|Aehr|Ibiden|Unimicron|Alchip|GUC|Socionext|Soitec|Shin-?Etsu|JSR|TOK\b|Axcelis|Ultra Clean|Ichor|MKS|Nova\b|FormFactor|Photronics|SpaceX|Globalstar|Unitree|First Solar"
INV = r"stock|shares\b|share price|valuation|investor|earnings|consensus|estimates|revenue|margin|market share|long-term winner|winner|loser|beneficiar|upside|downside|bull|bear|short sell|priced in|underestimat|overestimat"
prefix, n, files = sys.argv[1], int(sys.argv[2]), sorted(glob.glob("data/raw/*.json"))
done = {s for t in glob.glob("data/raw/*.txt") for s in re.findall(r"^### POST (\S+)$", open(t).read(), re.M)}
posts = []
for f in files:
    p = json.load(open(f))
    if p["slug"] in done:
        continue
    keep = [x.strip() for x in p["text"].split("\n") if len(x) > 40 and re.search(CO, x) or re.search(INV, x, re.I)]
    posts.append((p["slug"], f"### POST {p['slug']}\nTITLE: {p['title']}\n" + "\n".join(keep) + "\n"))
bins = [[] for _ in range(n)]
for s, t in sorted(posts, key=lambda x: -len(x[1])):
    min(bins, key=lambda b: sum(map(len, b))).append(t)
for i, b in enumerate(bins):
    pathlib.Path(f"data/raw/{prefix}{i}.txt").write_text("\n".join(b))
    print(prefix, i, len(b), "posts", sum(map(len, b)) // 4, "tokens")
