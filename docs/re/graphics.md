# Graphics text survey

All names are `g2d/<name>.txp` in NitroFS; `python -X utf8 tools/ndsgfx.py [PREFIX]` renders them to
`work/gfx_survey/`. Method: static sweep of all 1,234 images (two read-only reviewers on contact sheets),
2026-12-26. Not yet checked against a marker-build tour, so which screen loads which image is unproven.
The reviewers opened full size only what showed lettering on a thumbnail.

Container: six u32 offsets (NCGR, NCLR, NCER, NANR, ...; FFFFFFFF = absent) padded to 0x18; the whole file may be
LZ10, Huffman or RLE compressed. `g2d/*.NSCR` are screen maps for some UI screens (bg5557, bg5560, logic001,
name001, ofdb000/003, option001, otomono001, save001-004, select002/003, sina002, sukima002).

## To redraw (D5: all of it)

| Images | Japanese | Kind |
|---|---|---|
| ci6999, tit003 | はやりがみ / 流行り神2 / 都市伝説怪異事件 | title logo (no official English: D5 keeps it only if so; decide in phase 6) |
| tit001 | 初めから, 続きから, オプション設定, 音物保管室, 序章, シナリオ選択, 戻る, スタートボタンまたは画面をタッチしてください | title menu, several colour states |
| sina001 | スキップ, メニュー, バックログ, 戻る, オートプレイ, 選択肢までスキップ, オートスキップ, キャンセル, 済, 結論, 進める, ショートカット, セーブ, ロード, データ削除, 分岐ツリー, 推理ロジック, データベース, オプション, 氏名変更, シナリオ選択, タイトル画面 | in-game buttons and menu |
| option000 | 次の選択肢へ, セーブ, ロード, データ削除, データベース, 推理ロジック, オートスキップ, オートプレイ, バックログ, 分岐ツリー, キャンセル, 初期化, 決定, 本体切換, メッセージパネル | menu labels |
| bg5557, bg5560 | キーコンフィグ設定, 変更したいボタンを押して下さい; オプション設定 and its labels | config screens |
| name000 | 中止, 削除, 入力, 決定, 戻る, tabs あ/ア/漢, 苗字を変更します, 名前を変更します | name entry (also needs a Latin keyboard: engine work) |
| save000-004 | chapter names, シナリオ選択, 戻る, システム削除, 全体既読率, DB取得率, 総プレイ時間, セーブ位置, セーブ, ロード, データ削除 | save screens |
| select000-002 | chapter titles (below), 総合既読率, プレイするシナリオを選択して下さい, 最高評価, 既読率, 未読, メニュー, クラス ranks | scenario select |
| sukima000-002 | 戻る, 未読, 取得数, プレイするシナリオを選択して下さい, 隙間録, 被験者 | side-story screen |
| ofdb000-001 | F.O.A.F.ファイル データベース, 取得率, 戻る, 詳細, ファイルを選択してください | database screen |
| otomono000-002 | 取得数, 音物保管室, 名前, 取得条件, チェック, 一時停止, 戻る, 停止, ALLチェック | sound room |
| logic002, logic003 | 推理ロジック; 戻る, 前へ, 次へ, モード変更, 決定, 縮小, 拡大, 確定, mode names, キーワード一覧, 可, 否 | logic screen |
| ci8000-8060 | 総合評価 + chapter: 第零話 黒闇天 / 第一話 予知夢 / 第二話 心霊写真 / 最終話 流行り神 / 小暮編 エレベーター幽霊 / ゆうか編 作られた都市伝説 / かごめ編 座敷わらし | chapter result cards |
| ci9104, ci9105, ci9200-9205 | 可, 否; S A B C D ― クラス | judgement and rank marks |
| lp0005-0730 (about 75) | character names, one plate each | portrait name plates |
| lp2100-2730 (those with lettering) | ２０２号室, 女を描いた絵, ＪＯＦ事件, 劇場公演, ホテル, 賀茂泉家, エレベーター, 証拠品保管倉庫, Ｂ事件, 狗山女学校, 資料編纂室 | place and topic labels |
| ci4000-4006, ci4100-4105, ci4200-4209, ci4300-4304, ci4400-4401, ci4500-4501, ci4600-4603 | logic topic headlines, brush font (e.g. 鏡の下に隠されていたのは……) | about 40 banners |
| oftx0001-0200 | database term headers with kana reading (秘密結社 ... F.O.A.F.), match them to `OccultFile.dat` terms | 200 banners |
| ci6001, ci6100-6180 | staff credits (D3: English) | credits |
| anime0007 | 零 一 二 三 四 五 六 七: the number in the Courage gauge (missed by the survey, found on a text-check shot) | small number |
| ci8500 | 日本一 (company logo: keep) | logo |

The logic board draws pictures at 98%: every sprite of a cell is moved toward the cell's origin and rounded down, but
not scaled, so where a gap closes, the last column (or row) of one sprite lies under the next. Column 63 or 47 of a name
plate is never seen, nor row 63 of `lp2500`/`lp2600`; a letter's stem there vanished. `gfx.Sheet.on_board` gives the
map, and `gfx_plates.py`/`gfx_places.py` draw the names through it: the art looks torn in the file and whole on the
board. Script pictures (`ci`, `bg`) are drawn pixel for pixel.

## Text inside scene art (in scope under D5; redraw where the player is meant to read it)

| Images | What |
|---|---|
| ci2485-2489, ci2495 | six phone mails (次はあなたよ ... 私はここよ) |
| ci2260, ci2261, ci3005, ci2325 | blood writing, wall writing, threat note |
| lp2300.1, lp2305 | the theatre poster of ci2405 as a photo on the board of episode 2 (missed by the survey, found by the board tour) |
| ci2296, ci3000, ci3085, ci2405, ci1190-1191 (bg1190, bg1191) | newspaper clipping, TV caption, web board, theatre poster, two PC documents |
| ci2210, ci2245, ci2615, ci2881 | business cards, police ID |
| ci2375, ci2865 | staff and phone lists |
| ci2600, bg1410, bg1411 | maps |
| ci2015, ci2875, ci2880, ci2885, bg1285-1286, bg1296-1297 | room, door and elevator signs, police notebook |
| ci2045, ci2115, ci2205, ci2365, ci2395, ci2605, ci2610, ci2690, ci2705, bg1270, bg3000 | printed pages, letter, drink cans, book spines and covers, product box, manuscript, poster |
| bg0105.1 | the archive's door plaque 警察史編纂室 (these signs were missed by the survey: dark art hides lettering, and only thumbnails were read; `tools/gfx_signs.py`) |
| bg0125-0127, bg0130-0132 | 鴨根大学付属病院 on the hospital's canopy; 2号棟 over its reception |
| bg0240-0241, bg1255, bg1300-1302 | gate 須未乃大学, gravestone 曽我家代々之墓, theatre front 劇団千年紀 |
| bg0300, bg1740 | bus stop 子倉山 (not in the script; read Kokurayama), barrier 安全第一 |
| anime0701.11 | ビデオ1 on the video recorder's blue screen; only the tiles under the lettering are its own (48 x 16 px) |
| other bg*, ci2470, ci2484, ci2370, ci3020-3030, ci9000 | unreadable background signage and device art, charms (bg1265, ci2010): keep. Every picture was read again, brightened, in phase 8 |

## Where each is seen in the game (`tools/debug/tour.py`, cold boots; reviewed in phase 8)

| Images | Tour runs |
|---|---|
| every redrawn `ci` and `bg` (banners, result cards, marks, scene art, maps) | `pics_1` to `pics_4`: `gfx.art()` gives the list, so a new picture joins by itself |
| credits (ci6001, ci61xx) | `credits`, `credits_new` |
| title, logo | `title*` |
| sina, option, bg5557/5560, name, save, select, sukima, ofdb, otomono | `menu*`, `option_all`, `title_option*`, `names_*`, `slots_*`, `delete_*`, `select_*`, `sukima_all`, `sound_*`, `db_*` |
| oftx (term headers) | `db_001` to `db_181`, all 200 |
| logic002/003, lp plates, places and photos | `board_*` (whole boards), `modes_*`, `ask_answer` |
| anime0007 (Courage gauge) | message pages of `textqa.py`, `flow_*` |
| anime0701 (video screen), bg0105.1 (door plaque) | `video`; `flow_sukima_116` |

Labels made of several sprites (the credits' role and name) cannot be centred by drawing alone: `gfx/shifts.tsv` (image,
cell, sprite, dx; written whole by `tools/gfx_credits.py`) moves the sprites, and `gfx.shift_sprites` applies it in the
build.

## Latin only (leave)

bg9561, ci2410, ci2475, ci2640-2642, ci2675, ci3010, ci6002, face000, lp2000, nowloading, sina000, sina002.
