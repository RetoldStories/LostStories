# Existing tooling for this game (web search)

Date: 2026-11-04 (further reading added 2026-11-05). Audience: you (human). Method: 9 web searches in two rounds, plus 2 pages opened in round 2. Only search-result summaries were read; no linked page was opened, so every tool below is **unverified** until tried.

## Short answer

**I found no tool built specifically for Code Geass: Lost Stories** (no datamine repo, no asset extractor, no English patch). Searches for the Japanese title, "datamine", "story script extractor" and "translation mod" returned only wiki pages, news and generic Unity tooling. A global English version did exist: it was announced as in development ([Qoo News](https://news.qoo-app.com/en/post/134420/code-geass-lost-stories-globaltease)) and launched in September 2023 ([Anime News Network](https://www.animenewsnetwork.com/news/2023-09-13/code-geass-lost-stories-mobile-game-launches-in-english/.202236)). A forum post says its service ended around 2024-08-29 (see section 2 below). This corrects an earlier version of this page that called it still in development.

That is not a big obstacle. The game uses standard middleware, so **generic tools cover each problem we found**.

## Tools that fit our findings

| Our problem | Generic tool | Why it fits | Link |
|---|---|---|---|
| Voice audio is HCA-encrypted (cipher type 56) | **vgmstream**, **cridecoder** | Both decode CRI audio. cridecoder is documented to apply the per-AWB subkey automatically for type-56 HCA and can test candidate keys. We still need the game's main key. | [vgmstream issue 1520](https://www.github.com/vgmstream/vgmstream/issues/1520), [cridecoder on PyPI](https://pypi.org/project/cridecoder/0.3.7/) |
| Finding the HCA key | Method from a similar Unity game (MLTD) | The article describes intercepting the call `criWareUnity_SetDecryptionKey()` made through P/Invoke. In our case we can also read the key from the decompiled managed code. | [MLTD HCA key extraction](https://hozuki.github.io/categories/Tech/RE/en/2017-06-30-MLTD-HCA-Key-Extraction/) |
| Another game's walkthrough for the same key problem | ZenHax thread (Gundam: Iron-Blooded Orphans G) | Shows a worked example of keys for a CRI-based mobile game. | [ZenHax thread](https://www.zenhax.com/viewtopic.php@t=17705.html) |
| Live2D models (25,449 catalog entries) | **UnityPyLive2DExtractor**, **UnityLive2DExtractor** | Rebuild Live2D models from Unity bundles. | [UnityPyLive2DExtractor listing](https://awesome.ecosyste.ms/projects/github.com%2Fmos9527%2Funitypylive2dextractor) |
| Runtime English text | **XUnity.AutoTranslator** with BepInEx | Supports UGUI, NGUI, TextMeshPro and IMGUI. Install into the game folder, then edit the generated config. | [XUnity.AutoTranslator](https://github.com/bbepis/XUnity.AutoTranslator) (upstream; the link here was corrected from a third-party `aliasfree` repository on 2026-11-06) |
| Mapping hashed bundle names to asset paths | None found | Unity's Addressables documentation describes the catalog as the map from address to location. Our own parsing of `catalog.json` already does this, so we write our own script. | [Unity manual](https://docs.unity3d.com/Packages/com.unity.addressables@2.7/manual/AddressableAssetsOverview.html) |

Also seen in the results, possibly useful as examples of how others built game-specific translation or extraction projects: [KF3TL](https://github.com/Vorked/KF3TL) (Kemono Friends 3 translation) and [azurlanelive2dextract](https://github.com/sekian/azurlanelive2dextract). Neither is for this game.

## Further reading (added 2026-11-05)

| Writeup | What it covers | Why it matters for us |
|---|---|---|
| [Criware's USM format, Part 1](https://listed.to/@donmai/24921/criware-s-usm-format-part-1) by donmai (the author of WannaCRI), published 2021-05-24, about 4,100 words | History of Sofdec 2 and USM. The chunk format: identifiers `CRID`, `@SFV`, `@SFA`, chunk header (id and size), 24-byte payload header, payload types (stream, header, section_end, seek), frame time and padding. How "dictionary" payloads (`@UTF` tables) store key-value data | Background for the `.usm` work in [Code findings](07-code-findings.md). Our quick chunk reader and the WannaCRI tool follow this structure. It does **not** cover encryption or the video mask |

Status: **read in full on 2026-11-05** (downloaded the page and read the text). Findings:

- Correct and clear. Our files match it (see [Code findings](07-code-findings.md), section "USM structure check"). It does **not** cover encryption or the video mask, so that part rests on WannaCRI's source.
- One typo in the example: "type + (occurrence >> 5)" should be a **left** shift (`0x1A + (2 << 5) = 0x5A`). The worked bytes are right.
- The article's value-type table includes `double` (0x19), which its earlier type list leaves out.
- The page announces a Part 2 (chunk types in real files), but the author's list on the page shows only two other posts (2020 and 2022). **Part 2 appears not to be published** (checked 2026-11-05).
- **Link rot risk:** the page says the Listed platform shuts down on **2026-12-31**. The author's data stays in their Standard Notes account, but the URL may stop working. Consider saving the page to the Internet Archive for yourself. I did not store a copy of the article in this project, because it is the author's copyrighted text.

## Information sources for the game itself (not tools)

- [Official site](https://geass-game.com/)
- [Geass Wiki page](https://geass.miraheze.org/wiki/Code_Geass:_Lelouch_of_the_Rebellion_Lost_Stories)
- [Fandom wiki](https://codegeassloststories.fandom.com/wiki/Code_Geass_Lost_Stories_Wiki)
- [Japanese strategy wiki (ヘイグ)](https://h1g.jp/geassgame/): useful for matching character ids such as `101` or `512` to names.
- [Japanese Wikipedia](https://ja.wikipedia.org/wiki/%E3%82%B3%E3%83%BC%E3%83%89%E3%82%AE%E3%82%A2%E3%82%B9_%E5%8F%8D%E9%80%86%E3%81%AE%E3%83%AB%E3%83%AB%E3%83%BC%E3%82%B7%E3%83%A5_%E3%83%AD%E3%82%B9%E3%83%88%E3%82%B9%E3%83%88%E3%83%BC%E3%83%AA%E3%83%BC%E3%82%BA)

## What this means for the plan

1. No shortcut exists, so we continue with our own pipeline: decompile `Assembly-CSharp.dll`, find the CRI key and the `Zero.Config.Environment` host, then extract bundles with UnityPy.
2. The HCA key is the one piece with a documented method elsewhere. Reading it from the decompiled code should be easier than intercepting it at runtime.
3. Before relying on any tool above, test it on one file and note the result here.

## Limits of this search

The searches are US-only and summary-level. Japanese or Chinese communities (Twitter/X, Bilibili, Japanese blogs, Discord servers) may have private tools that do not show up. Worth a second search in Japanese with terms such as `ロススト 解析` or `ロススト アセット 抽出` if the first approach stalls.

## Second search (Japanese terms, developer sources, global version)

Searched in Japanese (`ロススト 解析 アセット 抽出`, `ロストストーリーズ 音声 抽出 HCA 復号 キー`) and for reverse engineering and datamine terms in English. Two pages were opened. Result: still **no game-specific tool or published key**, but three useful facts.

### 1. A global English version existed and has shut down

- The global (English) version launched in September 2023 ([Anime News Network](https://www.animenewsnetwork.com/news/2023-09-13/code-geass-lost-stories-mobile-game-launches-in-english/.202236)).
- A forum post says "EOS has come" with a date of 2024-08-29 ([SpaceBattles thread, page 26](https://forums.spacebattles.com/threads/code-geass-lost-stories.1115558/page-26)). The exact date is **not confirmed**: the page only implies it.
- The same thread says someone datamined the game after the global shutdown and that the English translations looked poor. **No name, link, repository or tool is given**, so we cannot reuse it. The English strings from that datamine would have been handy for translation work, but we have no access to them.
- The PC version we have is the Japanese DMM release (still running at the time of the 2025/2026 articles below). It is unknown whether it contains any English text.

### 2. Developer case study (how the game was built)

The Unity Japan case study ([unity3d.jp](https://unity3d.jp/game/f4samurai-codegeass/)) and a news summary ([ゲームメーカーズ](https://gamemakers.jp/article/2026_02_22_131778/)) describe the technology. It matches what we measured.

| Statement in the case study | Relevance for us |
|---|---|
| Built in Unity with the Universal Render Pipeline | Matches our finding of `Unity.RenderPipelines.Universal.Runtime.dll` |
| Timeline heavily extended with custom tracks (audio, effects, Live2D, post-processing, shader parameter swaps) | Cutscenes are likely Timeline assets inside bundles. Custom track types live in `Assembly-CSharp.dll`, so we need the decompile to read them |
| 3D backgrounds, 2D/Live2D and post-processing layered together | Explains the catalog's backgrounds, Live2D and effects categories |
| Custom editor extensions for designers (Knightmare Frame editing, debug tools) | Matches the shipped `Zero.Debug.*` and `DebugController` types |
| Vuplex WebView for the Windows/DMM version | Matches our finding of `VuplexWebViewWindows.dll` |

The article gives no details about encryption, the audio key, or text storage.

### 3. A worked example for the audio key

A Japanese note about another Unity game ([超速GP audio data analysis](https://note.com/note_s/n/na1b09cb3a85d)) describes the usual pipeline: `acbDecrypter` pulls HCA streams out of `.acb` and `.awb`, then a key decrypts them to WAV. The key is not public for our game, which fits our plan to read it from the decompiled code.

### Conclusion of the second search

1. The search is exhausted for public tooling. Plan unchanged: decompile, find the HCA key and the content host, extract with UnityPy.
2. The Japanese strategy wikis ([AppMedia](https://appmedia.jp/geass_ls), [Gamerch](https://gamerch.com/geass-ls/), [h1g](https://h1g.jp/geassgame/)) remain the best way to map character ids to names, and they may list story text for cross-checking.
3. If the dataminer's results ever surface (for example in a Discord), they could provide English strings. We would need to ask in community channels, which was not done.
