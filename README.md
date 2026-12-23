# MTG Foreign & Signed Finder

**English** | [中文](#中文)

Look up a Magic: The Gathering card and find out which printings are sold in a non-English language on **TCGplayer** and **Card Kingdom** (and optionally **Cardmarket**), with filters for language, foil/non-foil and signed cards.

Two scripts with identical features:

| Script | Output language |
| --- | --- |
| `mtg-foreign-signed-finder.py` | English |
| `mtg-foreign-signed-finder-zh.py` | Chinese (also accepts Chinese language names like `法语`) |

Plus `mtg-foreign-signed-watch.py`, which keeps watching for cards that aren't for sale yet and notifies you when they show up. See [Watching cards](#watching-cards).

## Getting started

No command-line experience needed. You only do steps 1 to 4 once.

**1. Open a terminal.**
- Mac: press `Cmd + Space`, type `Terminal`, press Enter.
- Windows: press the Windows key, type `PowerShell`, press Enter. On Windows, type `python` wherever this guide says `python3`.

**2. Check that Python is installed.** Type this and press Enter:

```bash
python3 --version
```

If it prints something like `Python 3.12.1`, you're set. If it says the command isn't found, install Python from [python.org/downloads](https://www.python.org/downloads/) (on Windows, tick "Add python.exe to PATH" in the installer), then open a new terminal window.

**3. Download this project.** Either click the green **Code** button on GitHub, choose **Download ZIP** and unzip it, or run:

```bash
git clone https://github.com/NeoNought47/mtg-foreign-signed-finder.git
```

**4. Install the one library it needs:**

```bash
python3 -m pip install requests
```

**5. Go into the project folder** (do this every time you open a new terminal). Type `cd ` (with a space after it), drag the project folder from Finder or Explorer into the terminal window, then press Enter:

```bash
cd ~/Downloads/mtg-foreign-signed-finder
```

Now you can run the examples below. Copy one, change the card name, press Enter.

## Common examples

The English script is `mtg-foreign-signed-finder.py`. Swap in `mtg-foreign-signed-finder-zh.py` for Chinese output.

**Look up one card** (every non-English printing on TCGplayer and Card Kingdom):

```bash
python3 mtg-foreign-signed-finder.py "Lightning Bolt"
```

**Only certain languages:**

```bash
python3 mtg-foreign-signed-finder.py "Sol Ring" -l jp            # Japanese only
python3 mtg-foreign-signed-finder.py "Sol Ring" -l fr,de,jp      # French, German or Japanese
python3 mtg-foreign-signed-finder.py "Counterspell" -l zh        # Simplified or Traditional Chinese
```

**Only foils, or only non-foils:**

```bash
python3 mtg-foreign-signed-finder.py "Simic Signet" -l fr --foil
python3 mtg-foreign-signed-finder.py "Sol Ring" -l jp --nonfoil
```

**Signed cards** (any language, English included):

```bash
python3 mtg-foreign-signed-finder.py "Demonic Tutor" --signed
python3 mtg-foreign-signed-finder.py "Demonic Tutor" --signed -l fr     # signed French only
python3 mtg-foreign-signed-finder.py "Lightning Bolt" --signed --foil   # signed foils
```

**Pick the sites:**

```bash
python3 mtg-foreign-signed-finder.py "Sol Ring" --site tcg           # TCGplayer only
python3 mtg-foreign-signed-finder.py "Sol Ring" --site ck            # Card Kingdom only (fast)
python3 mtg-foreign-signed-finder.py "Sol Ring" --cardmarket         # also Cardmarket (links only)
```

**A whole decklist.** Export your deck from Arena, MTGO, Moxfield, ManaBox and so on, save it as a file, then:

```bash
python3 mtg-foreign-signed-finder.py -f mydeck.txt
python3 mtg-foreign-signed-finder.py -f mydeck.txt --signed
python3 mtg-foreign-signed-finder.py -f ~/Downloads/moxfield_export.csv -l jp
```

**Save the results to a file** instead of reading them in the terminal:

```bash
python3 mtg-foreign-signed-finder.py -f mydeck.txt --signed > results.txt
```

**Save a Markdown report** with tables and clickable links (open it in Typora, Obsidian, VS Code, or paste it into Notion / GitHub):

```bash
python3 mtg-foreign-signed-finder.py "Ad Nauseam" --md ad-nauseam.md
python3 mtg-foreign-signed-finder.py -f mydeck.txt -l jp --md mydeck-jp.md
```

**Watch for cards that aren't for sale yet** (Mac only, see [Watching cards](#watching-cards)):

```bash
python3 mtg-foreign-signed-watch.py add "Demonic Tutor" -l fr --signed   # wait for a signed French one
python3 mtg-foreign-signed-watch.py add -f wishlist.txt -l jp            # watch every card on a list
python3 mtg-foreign-signed-watch.py list                                 # what you're watching
python3 mtg-foreign-signed-watch.py schedule 09:00                       # check every day at 9:00
python3 mtg-foreign-signed-watch.py report                               # what the last check found
python3 mtg-foreign-signed-watch.py remove 3                             # stop watching number 3
```

**Tips**
- Put the card name in quotes, especially when it has spaces or a comma: `"Liliana, Dreadhorde General"`.
- Use the card's **English** name. Capital letters don't matter.
- To get a file's path, drag the file into the terminal window instead of typing it.
- Press the **Up arrow** to bring back the last command, edit it, and press Enter again.
- Press `Ctrl + C` to stop a search that's taking too long.
- Add `-h` to any script to see all of its options: `python3 mtg-foreign-signed-finder.py -h`.
- Searches over many TCGplayer printings take time. Add `--max-products 10` to check only the 10 most relevant printings.

## Features

### Card name matching
- Use the card's **English name**. Matching is exact and case-insensitive.
- Variant info in brackets is ignored, so `Lightning Bolt (Borderless)` counts as `Lightning Bolt`.
- Double-faced cards: use the front face name (both sites list them that way), e.g. `Delver of Secrets`.
- Split cards match either half, e.g. `Fire` finds `Fire // Ice`.
- `--fuzzy` loosens matching to "name contains the query".

### Decklists (batch search)
- `--file` / `-f` searches every card in a decklist instead of one name: `-f mydeck.txt`. All other filters apply to every card, e.g. `-f mydeck.txt -l fr --signed`.
- Supported formats:
  - **Text** (`.txt` or anything else): Arena, MTGO, Moxfield, Archidekt and similar exports. Lines like `4 Lightning Bolt`, `4x Lightning Bolt`, `Lightning Bolt` or `1 Lightning Bolt (M11) 149 *F*` all work. Set codes, collector numbers, foil markers like `*F*`, `[SET]`, `#tags` and Moxfield `^tags^` are ignored. Section headings (`Deck`, `Sideboard`, `Commander`, `Companion`, `Maybeboard`, `// Sideboard`...) and MTGO's `SB:` prefix are understood. `Tokens` and Arena's `About` block are skipped, and lines starting with `#` or `//` are comments.
  - **CSV / TSV** (`.csv`, `.tsv`): exports from Moxfield, ManaBox, Deckbox, TCGplayer and similar. The card column is found by name (`Name`, `Card Name`, `Card`...), the quantity column too (`Count`, `Quantity`, `Qty`...). Commas, semicolons and tabs all work.
  - **MTGO `.dek`** files.
- The same card in several sections (e.g. main deck and sideboard) is searched once, with the quantities added up.
- Basic lands (including snow-covered ones and Wastes) are skipped.
- Double-faced and split cards are searched by their front face, so `Delver of Secrets // Insectile Aberration` (or with a single `/`) becomes `Delver of Secrets`.
- Each card gets its own `# [3/23] Lightning Bolt (x4)` heading, then the usual per-site results. At the end, a summary lists which cards had results on which site and which had none. A card whose search hit an error is listed separately so you can re-run it on its own.
- TCGplayer checks every printing one by one, so a whole deck takes a while (about 15 to 20 seconds per card in testing, so a 20-card list is roughly 5 to 7 minutes). `--max-products` makes it faster, `--site ck` is near-instant.

### Site selection
- `--site all` (default) searches TCGplayer and Card Kingdom.
- `--site tcg` or `--site tcgplayer` searches TCGplayer only.
- `--site ck` or `--site cardkingdom` searches Card Kingdom only.
- `--site cm` or `--site cardmarket` searches Cardmarket only.
- `--cardmarket` (or `--cm`) adds Cardmarket on top of whatever `--site` picks. **Cardmarket is never searched unless you ask for it.** See [Cardmarket](#cardmarket) for what it can and can't do.

### Language filter
- `--lang` / `-l` limits results to one or more languages. Without it, every language **except English** is included, or **every language** when `--signed` is used. Add `en` to include English, e.g. `-l en,jp`.
- Multiple languages mean "any of these": `-l fr,de,jp` shows French, German **or** Japanese.
- Separate with commas, or with spaces inside quotes: `-l "fr de jp"`.
- Codes, aliases and full English names can be mixed, case-insensitive: `-l french,ger,ja`.
- An unknown language prints an error listing the valid codes.

| Code | Language | Also accepted | Chinese names (`mtg-foreign-signed-finder-zh.py` only) |
| --- | --- | --- | --- |
| EN | English | eng, english | 英, 英语, 英文 |
| JP | Japanese | ja, jpn | 日, 日语, 日文 |
| CS | Chinese (Simplified) | zhs, chs, sc, simplified | 简, 简体, 简中, 简体中文 |
| CT | Chinese (Traditional) | zht, cht, tc, traditional | 繁, 繁体, 繁中, 繁体中文 |
| KR | Korean | ko, kor | 韩, 韩语, 韩文 |
| DE | German | ger, deu | 德, 德语, 德文 |
| FR | French | fra, fre | 法, 法语, 法文 |
| IT | Italian | ita | 意, 意语, 意大利语 |
| SP | Spanish | es, spa | 西, 西语, 西班牙语 |
| PT | Portuguese | por | 葡, 葡语, 葡萄牙语 |
| RU | Russian | rus | 俄, 俄语, 俄文 |
| PH | Phyrexian | phy | 非瑞克西亚, 非瑞克西亚语 |

`zh`, `cn` or `chinese` (and `中`, `中文` in the Chinese script) mean both Simplified and Traditional. Codes follow TCGplayer's own abbreviations, so Spanish is `SP`, but `es` works too.

### Foil filter
- `--foil` shows foils only, `--nonfoil` shows non-foils only. Default: both. They can't be used together.
- Combines with the language filter: `-l fr,de,jp --foil`.

### Signed filter
- `--signed` shows signed cards only, in **any language** (English included). `--unsigned` leaves signed cards out. Default: both. They can't be used together.
- Add `-l` to narrow down by language, e.g. `-l jp,de --signed` for signed Japanese or German only. Other filters combine too: `--signed --foil`.
- **TCGplayer** reads the listings themselves. Signed cards are photo listings, and whether a card is signed comes from the seller's own title and description. It counts wording like `Signed`, `Artist signed`, `Signed by ...`, `Autographed`, `with a signature` and `Artist Proof`, and ignores look-alikes like *Signature Spellbook*, `Signature Foil`, `not signed` and shipping wording such as `signature confirmation`. A seller who doesn't mention the signature won't be caught.
- With `--signed`, each signed listing is shown on its own: language, finish, price, condition, seller and the seller's title. If the signature is only mentioned in the description, the part that mentions it is shown.
- **Card Kingdom doesn't sell signed cards**, so with `--signed` it says so and is skipped.
- **Cardmarket** links get its own signed filter (`isSigned=Y`, or `N` with `--unsigned`).

### Output
- Before each site it says what it is looking for, e.g. `Searching TCGplayer for French foil Simic Signet...` or `Searching TCGplayer for signed Lightning Bolt in any language...` (Chinese script: `正在 TCGplayer 上找法语闪的 Simic Signet...`).
- **TCGplayer**: for each printing with matching listings, shows the set, product link, and per language and finish the number of listings, total quantity and lowest price.
- **Card Kingdom**: for each matching printing, shows the set, variant, product link, language, finish, retail price and stock.
- Each site ends with a one-line summary.
- In a terminal, TCGplayer shows a progress line like `[3/15] Commander 2013` that updates in place. It is printed to stderr and hidden when output isn't a terminal, so redirecting to a file stays clean.

### Markdown report
`--markdown FILE` (or `--md FILE`) also saves the results as a Markdown file. The terminal output stays the same.
- The top line has the date and the search conditions (languages, finish, signed, sites).
- **TCGplayer** table: printing (linked), language, finish, listings / cards, lowest price. With `--signed`: price, condition, seller and the seller's title for each signed listing.
- **Card Kingdom** table: printing (linked), language, finish, price, stock.
- **Cardmarket** table (with `--cardmarket`): printing, price guide, filtered links.
- A **Cheapest** line with the lowest priced match on TCGplayer or in-stock Card Kingdom.
- With `-f`, the file starts with an **Overview** table: each card, its quantity, `printings with matches / printings` on TCGplayer, matching printings on Card Kingdom, and the cheapest price. Then one section per card.
- The Chinese script writes the report in Chinese.

### Cardmarket
Cardmarket's website is behind Cloudflare bot protection and its API needs an approved seller account, so the script **can't read Cardmarket listings** and can't tell whether a printing is in stock. What it does instead:
- Finds every printing from Cardmarket's public product catalog, with set names from [Scryfall](https://scryfall.com). Art Series cards are left out. A few special printings Scryfall doesn't map show as `Cardmarket expansion #id`.
- Shows Cardmarket's price guide for each printing: lowest and trend price, normal and foil. **These cover all languages together.**
- Gives a link to each printing with Cardmarket's own filters already applied: language, `--foil`/`--nonfoil` and `--signed`/`--unsigned`. Open it in a browser to see the matching listings.
- With `-l`, there is one link per language. Without `-l`, links aren't filtered by language. Cardmarket has no Phyrexian filter, so `PH` is left out.
- Printings are listed newest first, capped by `--max-products`.

### Other options

| Option | Default | What it does |
| --- | --- | --- |
| `--markdown FILE`, `--md FILE` | off | Also save the results as a Markdown report, see [Markdown report](#markdown-report) |
| `--max-products N` | 80 | Max number of printings to check on TCGplayer / list on Cardmarket |
| `--delay SECONDS` | 0.7 | Pause between TCGplayer requests |
| `--cache-hours H` | 12 | How long to reuse the downloaded Card Kingdom / Cardmarket files (`--ck-cache-hours` still works) |
| `--debug` | off | Print raw API fields, an unfiltered language breakdown, and every Card Kingdom match |
| `-h` | | Show help, including the language code list |

### Reliability
- Requests that hit rate limits or server errors (429, 5xx) are retried up to 3 times with increasing waits.
- A failed printing is reported and skipped; the rest of the search continues.
- An error on one site doesn't stop the other site from being searched.

## Watching cards

If a card isn't for sale today, `mtg-foreign-signed-watch.py` can check for you every day and send a macOS notification when a matching listing shows up. You can watch several cards at once.

```bash
python3 mtg-foreign-signed-watch.py add "Demonic Tutor" -l fr --signed   # French signed Demonic Tutor
python3 mtg-foreign-signed-watch.py add "Sol Ring" -l jp,de --foil        # Japanese or German foil Sol Ring
python3 mtg-foreign-signed-watch.py add -f mydeck.txt -l fr --signed      # every card in a decklist
python3 mtg-foreign-signed-watch.py list                                  # what you're watching
python3 mtg-foreign-signed-watch.py schedule 09:00                        # check every day at 9:00
```

| Command | What it does |
| --- | --- |
| `add NAME [filters]` | Add a card. Takes the same `-l`, `--foil`/`--nonfoil`, `--signed`/`--unsigned`, `--site`, `--fuzzy`, `--max-products` as the finder. It checks right away and shows what's there now; after that you're only told about listings that are new. `--no-check` skips the first check. |
| `add -f DECKLIST [filters]` | Add every card in a decklist, each as its own watch with the same filters. Same formats as the finder's `--file` (text, CSV/TSV, MTGO `.dek`); basic lands are skipped. A card you're already watching with the same filters is skipped. The first check covers all of them, so a big list takes a while. |
| `list` | Show every watch with its number, when it was last checked, how many listings matched and which decklist it came from, plus whether the daily check is on. |
| `remove N [N ...]` | Remove watches by number. `remove --from mydeck.txt` removes every watch added from that decklist, `remove --all` empties the list. |
| `check [N ...]` | Check now (all watches, or only these numbers). `--notify` also sends a notification when something new shows up. |
| `report` | Show the results of the last check. |
| `schedule [HH:MM]` | Check every day at that time (default 09:00). If the Mac is asleep then, it checks when it wakes up. Running it again changes the time. |
| `unschedule` | Stop the daily check. |

Add `--zh` to any command for Chinese output. The schedule remembers it, so `schedule 09:00 --zh` gives Chinese notifications.

How it works:
- "New" means a listing it hasn't seen before. On TCGplayer each seller's listing counts separately, so a second seller listing the same card is new. On Card Kingdom a printing counts once it is in stock.
- The notification says how many new listings were found and for which cards. Run `report` for prices, sellers and links.
- It watches TCGplayer and Card Kingdom. Signed watches only use TCGplayer, since Card Kingdom doesn't sell signed cards. Cardmarket can't be watched because the script can't read its listings.
- The daily check is a macOS launchd job at `~/Library/LaunchAgents/com.mtg-foreign-signed-finder.watch.plist`. Your Mac has to be on (asleep is fine). macOS may ask once to allow notifications.
- The watch list, last report and log are in `~/.config/mtg-foreign-signed-finder/`.

## How it works and limitations

- **TCGplayer** is queried through the internal API its website uses. The script searches for the card, keeps exact name matches, then asks for listings of each printing filtered by language. Printings with many versions (Sol Ring has 100+) take a few minutes; use `--max-products` to limit. If TCGplayer changes its API the script will break; run with `--debug` to see what changed.
- **Card Kingdom** sells almost only English cards, and its price list has no language field. The script detects foreign printings from the variant and set name, so it only finds printings Card Kingdom lists as their own version, such as WAR Japanese alternate art planeswalkers, Phyrexian language cards and SNC multilingual box toppers. "No matching printings" is usually the real answer, not a bug. With `-l en`, every printing without a language word counts as English.
- The first Card Kingdom search downloads the full price list (large) and caches it in `~/.cache/mtg-foreign-signed-finder/`. The first Cardmarket search does the same with its catalog and price guide.
- **Cardmarket** only gets filtered links and price guide numbers, not real listings. See [Cardmarket](#cardmarket).

---

## 中文

查一张万智牌在 **TCGplayer** 和 **Card Kingdom**（可选 **Cardmarket**）上，哪些版本有外语（非英文）在卖，可以按语言、闪/平和签名过滤。

两个脚本功能完全一样：

| 脚本 | 输出语言 |
| --- | --- |
| `mtg-foreign-signed-finder.py` | 英文 |
| `mtg-foreign-signed-finder-zh.py` | 中文（`-l` 也能直接写 `法语` 这样的中文名） |

另外还有 `mtg-foreign-signed-watch.py`，用来蹲现在还没货的卡，有货时通知你。见 [蹲卡](#蹲卡)。

### 开始使用

不会命令行也没关系，照着做就行。第 1 到 4 步只需要做一次。

**1. 打开终端。**
- Mac：按 `Cmd + 空格`，输入 `Terminal`（或"终端"），回车。
- Windows：按 Windows 键，输入 `PowerShell`，回车。Windows 上下面所有的 `python3` 都改成 `python`。

**2. 确认装了 Python。** 输入下面这行，回车：

```bash
python3 --version
```

如果显示类似 `Python 3.12.1` 就没问题。如果提示找不到命令，去 [python.org/downloads](https://www.python.org/downloads/) 下载安装（Windows 安装时记得勾选 "Add python.exe to PATH"），装完重新打开一个终端窗口。

**3. 下载这个项目。** 可以在 GitHub 页面点绿色的 **Code** 按钮，选 **Download ZIP** 再解压；或者运行：

```bash
git clone https://github.com/NeoNought47/mtg-foreign-signed-finder.git
```

**4. 安装它需要的一个库：**

```bash
python3 -m pip install requests
```

**5. 进入项目文件夹**（每次打开新终端都要做）。先输入 `cd `（后面带一个空格），然后把项目文件夹从访达或资源管理器拖进终端窗口，回车：

```bash
cd ~/Downloads/mtg-foreign-signed-finder
```

现在就可以用下面的例子了：复制一条，改成你要的牌名，回车。

### 常用例子

中文版脚本是 `mtg-foreign-signed-finder-zh.py`，英文版是 `mtg-foreign-signed-finder.py`，用法完全一样。

**查一张卡**（TCGplayer 和 Card Kingdom 上所有外语版本）：

```bash
python3 mtg-foreign-signed-finder-zh.py "Lightning Bolt"
```

**只看某些语言：**

```bash
python3 mtg-foreign-signed-finder-zh.py "Sol Ring" -l 日语             # 只看日语
python3 mtg-foreign-signed-finder-zh.py "Sol Ring" -l 法语,德语,日语    # 法语、德语或日语
python3 mtg-foreign-signed-finder-zh.py "Counterspell" -l 中文         # 简体或繁体中文
```

**只看闪卡，或只看平卡：**

```bash
python3 mtg-foreign-signed-finder-zh.py "Simic Signet" -l 法语 --foil
python3 mtg-foreign-signed-finder-zh.py "Sol Ring" -l 日语 --nonfoil
```

**签名卡**（任意语言，包括英文）：

```bash
python3 mtg-foreign-signed-finder-zh.py "Demonic Tutor" --signed
python3 mtg-foreign-signed-finder-zh.py "Demonic Tutor" --signed -l 法语    # 只要法语签名的
python3 mtg-foreign-signed-finder-zh.py "Lightning Bolt" --signed --foil    # 签名闪
```

**选择网站：**

```bash
python3 mtg-foreign-signed-finder-zh.py "Sol Ring" --site tcg         # 只查 TCGplayer
python3 mtg-foreign-signed-finder-zh.py "Sol Ring" --site ck          # 只查 Card Kingdom（很快）
python3 mtg-foreign-signed-finder-zh.py "Sol Ring" --cardmarket       # 加上 Cardmarket（只给链接）
```

**查整个卡表。** 从 Arena、MTGO、Moxfield、ManaBox 等导出卡表存成文件，然后：

```bash
python3 mtg-foreign-signed-finder-zh.py -f mydeck.txt
python3 mtg-foreign-signed-finder-zh.py -f mydeck.txt --signed
python3 mtg-foreign-signed-finder-zh.py -f ~/Downloads/moxfield_export.csv -l 日语
```

**把结果存到文件里**，不在终端里看：

```bash
python3 mtg-foreign-signed-finder-zh.py -f mydeck.txt --signed > 结果.txt
```

**导出 Markdown 报告**，带表格和可点的链接（用 Typora、Obsidian、VS Code 打开，或者贴进 Notion / GitHub）：

```bash
python3 mtg-foreign-signed-finder-zh.py "Ad Nauseam" --md ad-nauseam.md
python3 mtg-foreign-signed-finder-zh.py -f mydeck.txt -l 日语 --md 卡表-日语.md
```

**蹲现在还没货的卡**（只支持 Mac，详见 [蹲卡](#蹲卡)）：

```bash
python3 mtg-foreign-signed-watch.py --zh add "Demonic Tutor" -l 法语 --signed   # 蹲法语签名的
python3 mtg-foreign-signed-watch.py --zh add -f wishlist.txt -l 日语            # 蹲一个清单里的所有卡
python3 mtg-foreign-signed-watch.py --zh list                                   # 看看在蹲什么
python3 mtg-foreign-signed-watch.py --zh schedule 09:00                         # 每天 9 点自动检查
python3 mtg-foreign-signed-watch.py --zh report                                 # 上次检查查到了什么
python3 mtg-foreign-signed-watch.py --zh remove 3                               # 不蹲 3 号了
```

**小技巧**
- 牌名要加引号，特别是有空格或逗号的：`"Liliana, Dreadhorde General"`。
- 用牌的**英文名**，大小写无所谓。
- 要输入文件路径时，直接把文件拖进终端窗口，不用手打。
- 按**向上方向键**可以调出上一条命令，改一改再回车。
- 查得太久想停下来，按 `Ctrl + C`。
- 任何脚本后面加 `-h` 可以看所有参数：`python3 mtg-foreign-signed-finder-zh.py -h`。
- TCGplayer 版本多的牌查得慢，加 `--max-products 10` 只查最相关的 10 个版本。

### 功能

#### 牌名匹配
- 用牌的**英文名**，精确匹配，不分大小写。
- 忽略括号里的版本说明，`Lightning Bolt (Borderless)` 也算 `Lightning Bolt`。
- 双面牌用正面的名字（两家网站都是这样列的），例如 `Delver of Secrets`。
- 分体牌输入任意一半都能匹配，例如 `Fire` 能找到 `Fire // Ice`。
- `--fuzzy` 放宽为"名称包含输入内容即可"。

#### 卡表（批量查询）
- `--file` / `-f` 用来代替单个牌名，批量查一个卡表里的所有卡：`-f mydeck.txt`。其他过滤条件会作用到每一张卡，例如 `-f mydeck.txt -l 法语 --signed`。
- 支持的格式：
  - **文本**（`.txt` 或其他后缀）：Arena、MTGO、Moxfield、Archidekt 等导出的卡表。`4 Lightning Bolt`、`4x Lightning Bolt`、`Lightning Bolt`、`1 Lightning Bolt (M11) 149 *F*` 这几种写法都可以。系列代码、收藏编号、`*F*` 这类闪卡标记、`[SET]`、`#标签` 和 Moxfield 的 `^标签^` 会被忽略。能识别分区标题（`Deck`、`Sideboard`、`Commander`、`Companion`、`Maybeboard`、`// Sideboard` 等）和 MTGO 的 `SB:` 前缀。`Tokens` 分区和 Arena 的 `About` 部分会跳过，`#` 或 `//` 开头的行当作注释。
  - **CSV / TSV**（`.csv`、`.tsv`）：Moxfield、ManaBox、Deckbox、TCGplayer 等导出的表格。按列名找牌名列（`Name`、`Card Name`、`Card` 等）和数量列（`Count`、`Quantity`、`Qty` 等）。逗号、分号、Tab 分隔都可以。
  - **MTGO 的 `.dek`** 文件。
- 同一张卡出现在多个分区（比如主牌和备牌）只查一次，数量会加在一起。
- 基本地（包括雪境基本地和 Wastes）会跳过。
- 双面牌和分体牌按正面名字查，`Delver of Secrets // Insectile Aberration`（或者用单斜杠 `/`）会按 `Delver of Secrets` 查。
- 每张卡有一个 `# [3/23] Lightning Bolt（4 张）` 这样的标题，下面是平常的各网站结果。最后有一份汇总：哪些卡在哪家有结果、哪些没结果。查询出错的卡会单独列出来，方便单独再查。
- TCGplayer 要逐个版本查，整副牌会比较久（实测每张卡大约 15 到 20 秒，20 种卡大概要 5 到 7 分钟）。加 `--max-products` 能快一些，`--site ck` 几乎是秒出。

#### 选择网站
- `--site all`（默认）查 TCGplayer 和 Card Kingdom。
- `--site tcg` 或 `--site tcgplayer` 只查 TCGplayer。
- `--site ck` 或 `--site cardkingdom` 只查 Card Kingdom。
- `--site cm` 或 `--site cardmarket` 只查 Cardmarket。
- `--cardmarket`（或 `--cm`）在 `--site` 选的网站之外再加上 Cardmarket。**不加参数时不会查 Cardmarket。** 它能做什么、不能做什么见下面的 [Cardmarket](#cardmarket-1) 一节。

#### 语言过滤
- `--lang` / `-l` 只看指定的一种或多种语言。不加时包含**除英语外**的所有语言；用 `--signed` 时则包含**所有语言**。要包含英语就加上 `en`，例如 `-l en,jp`。
- 多种语言表示"其中之一"：`-l fr,de,jp` 会列出法语、德语**或**日语。
- 用逗号分隔，或者加引号用空格分隔：`-l "fr de jp"`。中文版还支持中文逗号和顿号：`-l 法语、德语，日语`。
- 代码、别名、英文全名可以混着写，不分大小写：`-l french,ger,ja`。
- 输错语言会报错，并列出所有可用代码。
- 完整的代码和别名见上方英文部分的 [语言代码表](#language-filter)。中文版额外接受表格最后一列的中文名。
- `zh`、`cn`、`chinese`（中文版还有 `中`、`中文`）表示简繁中文都要。代码用的是 TCGplayer 自己的缩写，所以西班牙语是 `SP`，不过写 `es` 也能识别。

#### 闪/平过滤
- `--foil` 只看闪卡，`--nonfoil` 只看平卡，默认都看。两个不能同时用。
- 可以和语言过滤一起用：`-l fr,de,jp --foil`。

#### 签名过滤
- `--signed` 只看签名卡，**不限语言**（包括英文）。`--unsigned` 排除签名卡。默认都看，两个不能同时用。
- 想限定语言就加 `-l`，例如 `-l jp,de --signed` 只看日文或德文的签名卡。也能和其他过滤一起用：`--signed --foil`。
- **TCGplayer** 直接读挂单。签名卡都是卖家拍照上传的挂单，是否签名是根据卖家自己写的标题和描述判断的。会识别 `Signed`、`Artist signed`、`Signed by ...`、`Autographed`、`with a signature`、`Artist Proof` 这类写法，并排除 *Signature Spellbook* 系列、`Signature Foil` 版本、`not signed`，以及 `signature confirmation`（寄件签收）这类看起来像但不是签名的词。卖家没写签名的就识别不了。
- 用 `--signed` 时每张签名卡单独列一行：语言、闪/平、价格、品相、卖家和卖家写的标题。签名只写在描述里的，会显示描述中提到签名的那一段。
- **Card Kingdom 不卖签名卡**，用 `--signed` 时会提示并跳过。
- **Cardmarket** 的链接会带上它自己的签名筛选（`isSigned=Y`，用 `--unsigned` 时是 `N`）。

#### 输出
- 每查一家网站前先说明在找什么，例如 `正在 TCGplayer 上找法语闪的 Simic Signet...`、`正在 TCGplayer 上找任意语言签名的 Lightning Bolt...`。
- **TCGplayer**：每个有符合条件挂单的版本，列出系列、商品链接，以及每种语言和闪/平的挂单数、总张数、最低价。
- **Card Kingdom**：每个符合条件的版本，列出系列、版本描述、商品链接、语言、闪/平、售价和库存。
- 每家网站最后有一行小结。
- 在终端里运行时，TCGplayer 会显示一行原地刷新的进度，例如 `[3/15] Commander 2013`。这行输出到 stderr，输出重定向到文件时不显示，不会弄乱结果。

#### Markdown 报告
`--markdown 文件`（简写 `--md 文件`）会把结果另存成 Markdown 文件，终端里的输出不变。
- 开头一行是查询时间和条件（语言、闪/平、签名、网站）。
- **TCGplayer** 表格：版本（带链接）、语言、闪/平、挂单 / 张数、最低价。加 `--signed` 时每条签名挂单一行：价格、品相、卖家、卖家写的标题。
- **Card Kingdom** 表格：版本（带链接）、语言、闪/平、售价、库存。
- **Cardmarket** 表格（加 `--cardmarket` 时）：版本、价格指导、筛选好的链接。
- 最后一行**最便宜**：TCGplayer 或 Card Kingdom 有库存的结果里最低的价格。
- 用 `-f` 批量查询时，文件开头先有一张**总览**表：每张卡、数量、TCGplayer 上 `有结果的版本数 / 总版本数`、Card Kingdom 符合条件的版本数、最便宜的价格。后面每张卡一节。
- 英文脚本导出英文报告，中文脚本导出中文报告。

#### Cardmarket
Cardmarket 网站有 Cloudflare 反爬，API 又需要审核过的卖家账号，所以脚本**读不到 Cardmarket 的挂单**，也没法知道某个版本有没有货。它做的是：
- 从 Cardmarket 公开的商品目录里找出所有版本，系列名来自 [Scryfall](https://scryfall.com)。Art Series 艺术卡会被排除。少数 Scryfall 没对应上的特殊版本显示为 `Cardmarket 系列 #编号`。
- 显示每个版本的 Cardmarket 价格指导：平卡和闪卡的最低价、趋势价。**这是所有语言合在一起的价格。**
- 给出每个版本的链接，已经套好 Cardmarket 自己的筛选：语言、`--foil`/`--nonfoil`、`--signed`/`--unsigned`。在浏览器里打开就能看到符合条件的挂单。
- 用 `-l` 时每种语言一个链接；不加 `-l` 时链接不按语言筛选。Cardmarket 没有 Phyrexian 语的筛选，`PH` 会被略过。
- 版本按从新到旧排列，数量受 `--max-products` 限制。

#### 其他参数

| 参数 | 默认值 | 作用 |
| --- | --- | --- |
| `--markdown 文件`、`--md 文件` | 关 | 同时把结果导出成 Markdown 报告，见 [Markdown 报告](#markdown-报告) |
| `--max-products N` | 80 | TCGplayer 最多查几个版本 / Cardmarket 最多列几个版本 |
| `--delay 秒数` | 0.7 | TCGplayer 每次请求的间隔 |
| `--cache-hours 小时` | 12 | Card Kingdom / Cardmarket 下载的数据缓存多久（旧的 `--ck-cache-hours` 也能用） |
| `--debug` | 关 | 打印接口原始字段、不过滤时的语言分布，以及 Card Kingdom 的每条匹配 |
| `-h` | | 显示帮助，包括语言代码列表 |

#### 稳定性
- 遇到限流或服务器错误（429、5xx）会自动重试，最多 3 次，等待时间逐次加长。
- 某个版本请求失败会提示并跳过，其他版本继续查。
- 一家网站出错不影响另一家。

### 蹲卡

想要的卡今天没货的话，`mtg-foreign-signed-watch.py` 可以每天帮你查一次，有符合条件的挂单时弹 macOS 通知。可以同时蹲多张卡。

```bash
python3 mtg-foreign-signed-watch.py --zh add "Demonic Tutor" -l 法语 --signed   # 蹲法语签名的 Demonic Tutor
python3 mtg-foreign-signed-watch.py --zh add "Sol Ring" -l jp,de --foil          # 蹲日语或德语闪的 Sol Ring
python3 mtg-foreign-signed-watch.py --zh add -f mydeck.txt -l 法语 --signed     # 蹲整个卡表里的每张卡
python3 mtg-foreign-signed-watch.py --zh list                                    # 查看在蹲什么
python3 mtg-foreign-signed-watch.py --zh schedule 09:00                          # 每天 9 点自动检查
```

| 命令 | 作用 |
| --- | --- |
| `add 牌名 [过滤条件]` | 添加要蹲的卡。过滤参数和查询脚本一样：`-l`、`--foil`/`--nonfoil`、`--signed`/`--unsigned`、`--site`、`--fuzzy`、`--max-products`。添加后会马上查一次，显示现在已有的挂单；之后只提醒新出现的。加 `--no-check` 可以跳过这次检查。 |
| `add -f 卡表 [过滤条件]` | 把卡表里的每张卡都加进来，每张卡单独一条，过滤条件相同。支持的格式和查询脚本的 `--file` 一样（文本、CSV/TSV、MTGO `.dek`），基本地会跳过。已经用相同条件在蹲的卡会跳过。第一次检查会把所有卡都查一遍，卡多的话比较久。 |
| `list` | 列出所有在蹲的卡：编号、上次检查时间、匹配到几条挂单、来自哪个卡表，以及每日自动检查有没有开。 |
| `remove 编号 [编号 ...]` | 按编号删除。`remove --from mydeck.txt` 删除从这个卡表加进来的所有条目，`remove --all` 清空清单。 |
| `check [编号 ...]` | 立刻检查（全部，或只查指定编号）。加 `--notify` 时有新挂单会弹通知。 |
| `report` | 查看上次检查的结果。 |
| `schedule [HH:MM]` | 每天在这个时间自动检查（默认 09:00）。到点时电脑在睡眠的话，唤醒后补查。再运行一次可以改时间。 |
| `unschedule` | 关闭每日自动检查。 |

任何命令加 `--zh` 都是中文输出。`schedule` 会记住这个设置，所以 `schedule 09:00 --zh` 之后的通知也是中文。

原理：
- "新挂单"指以前没见过的挂单。TCGplayer 上每个卖家的挂单单独算，所以又有一个卖家挂了同一张卡也算新的。Card Kingdom 上某个版本有库存就算一条。
- 通知里会写有几条新挂单、是哪张卡。价格、卖家和链接用 `report` 查看。
- 查 TCGplayer 和 Card Kingdom。签名卡只查 TCGplayer，因为 Card Kingdom 不卖签名卡。Cardmarket 读不到挂单，所以没法蹲。
- 每日检查是一个 macOS launchd 任务，文件在 `~/Library/LaunchAgents/com.mtg-foreign-signed-finder.watch.plist`。电脑需要开着（睡眠也可以）。第一次弹通知时 macOS 可能会问你是否允许。
- 蹲卡清单、上次结果和日志都在 `~/.config/mtg-foreign-signed-finder/`。

### 原理和限制

- **TCGplayer** 用的是网页前端的内部接口。脚本先搜索牌名、保留名字完全匹配的版本，再按语言逐个查挂单。版本多的牌（比如 Sol Ring 有 100 多个版本）要跑几分钟，可以用 `--max-products` 限制。TCGplayer 改接口时脚本会失效，用 `--debug` 看哪里变了。
- **Card Kingdom** 基本只卖英文卡，价格表里也没有语言字段。脚本根据版本描述和系列名判断语言，所以只能查到它单独列成一个版本的外语印刷，比如 WAR 日文异画鹏洛客、Phyrexian 语版本、SNC 多语言盒顶卡。显示"没有符合条件的版本"通常就是真实情况，不是脚本坏了。用 `-l en` 时，版本描述里没有语言词的都算英语。
- 第一次查 Card Kingdom 会下载全量价格表（文件较大），缓存在 `~/.cache/mtg-foreign-signed-finder/`。第一次查 Cardmarket 也会下载并缓存它的商品目录和价格指导。
- **Cardmarket** 只能给出筛选链接和价格指导，读不到真实挂单，详见 [Cardmarket](#cardmarket-1)。
