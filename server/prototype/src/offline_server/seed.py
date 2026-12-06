"""A minimal made-up account for the fixed user ([login] fixed_user).

Picked from the master lists, not copied from any real account: three
starter cards at level 1 with their characters and default costumes, three
KMFs with all their parts, a MAIN1 deck, the eight statuses, an empty arena
entry, one background, the first emblem, the six pilot type ranks at level 1,
a gameUser at rank 20, main story cleared up to 2-22 (with every quest it
needs, quests.py) and a few items. The numbers
are rules (rules/fixed-user.toml). Values the master lists do not give
(points, names, dates) are guesses. Fields come from the wire models in
models.py and the field lists in local/work/server/offline/model_schemas.json.

Picks: the cards are the first playable card (one with a rarity) of each of
the first three characters (in today's master lists 101001, 102001, 103001),
with stats from their master rows; the KMFs are the first three (1001 to 1003)
with all their parts, the first by sortKey selected: the client drops a KMF's
weapon list when the account lacks any of its master parts, and the profile
page then fails (every KMF of the real account owns all its parts, exactly one
selected). gameUser shows the first card on the menu (myPageCard
is its master row) and the first KMF part at home. Status ids are those of the
real menu page; their points (rules) are guesses. The profile page needs
an emblem that exists (the rules' emblem, the first in emblemList, which the real account
also wears) and a rank row for every pilot type (ATTRIBUTES); the exp to rank 2
is a guess (real rows: 1 at rank 3, 2 at ranks 4 to 8).

The rank and the quest open training rooms 1 and 2 by their real conditions
(room 3 needs rank 40 and stays locked, to test that state too); the items are skip
tickets and the first training notes, to try finishing early and a bonus
level-up (docs/42-training.md), and free gacha currency (Sakuradite, 1,000,000:
over 300 10-pulls) and gacha tickets (docs/43-gacha.md), and pizza to refill
stamina (stamina.py). The ACP row refills like the real one (checkPeriod 6,
periodicPoint 1); the other statuses do not refill.

The fixed account is made once, on first use. After a change here or in
rules/fixed-user.toml, run `cgls-manager user delete` (server stopped) so it is made
again.
"""

import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

from offline_server import quests, rules
from offline_server.models import GameUser, UserCard, UserDeck, UserStatus
from offline_server.store import JAPAN, new_row_id, now
from offline_server.wire import Json

ATTRIBUTES = ["KING", "QUEEN", "ROOK", "BISHOP", "KNIGHT", "STAR"]
# Card stats copied from the master card row into the account's card.
CARD_STATS = [
  "avoidRate",
  "blockNum",
  "cost",
  "defenseAdjust",
  "farAttackAdjust",
  "farAttackInterval",
  "farHitAccuracy",
  "hp",
  "nearAttackAdjust",
  "nearAttackInterval",
  "nearHitAccuracy",
  "relocationTime",
  "strength",
]


def load(master: Path, name: str) -> list[Json]:
  return rules.master_list(master, name)


def starter_cards(cards: list[Json]) -> list[Json]:
  """The first playable cards of different characters."""
  picked: list[Json] = []
  charas: set[int] = set()
  for card in cards:
    if "rarity" in card and card["charaId"] not in charas:
      picked.append(card)
      charas.add(card["charaId"])
    if len(picked) == rules.current().fixed_user.card_count:
      break
  return picked


def user_card(card: Json, created: str) -> Json:
  row = UserCard(
    avoid_rate=0,
    block_num=0,
    bonds_level=1,
    bonds_point=0,
    bonus_list=[],
    card_id=card["cardId"],
    card_skill_level1=1,
    card_skill_level2=1,
    card_skill_locked1=card.get("cardSkillLocked1", False),
    card_skill_locked2=card.get("cardSkillLocked2", True),
    cost=0,
    costume_id=card.get("defaultCostumeId"),
    created_at=created,
    defense_adjust=0,
    expedition_dead_flg=False,
    experience=0,
    far_attack_adjust=0,
    far_attack_interval=0,
    far_hit_accuracy=0,
    favorite=False,
    hp=0,
    is_archive_new=False,
    is_new=False,
    lb_count=0,
    level=1,
    near_attack_adjust=0,
    near_attack_interval=0,
    near_hit_accuracy=0,
    relocation_time=0,
    revision=0,
    revision_class=0,
    strength=0,
    unlocked_feature_id_list=[],
    user_card_id=new_row_id(),
  ).model_dump(by_alias=True)
  row.update({k: card[k] for k in CARD_STATS if k in card})
  return row


def user_kmf(kmf: Json, created: str) -> Json:
  return {
    "createdAt": created,
    "expeditionDeadFlg": False,
    "favorite": False,
    "first": False,
    "isInStorage": False,
    "isNew": False,
    "knightmareFrameId": kmf["knightmareFrameId"],
    "protection": False,
    "skillPoint": 0,
    "useCustomColor": False,
    "userKnightmareFrameId": new_row_id(),
  }


def user_customize(
  part: Json, user_kmf_id: str, created: str, selected: bool
) -> Json:
  return {
    "attack": part.get("attack", 0),
    "attackType": part.get("attackType", ""),
    "attackTypeDescription": part.get("attackTypeDescription", ""),
    "blockNum": part.get("blockNum", 0),
    "bonusList": [],
    "cost": part.get("cost", 0),
    "createdAt": created,
    "defense": part.get("defense", 0),
    "knightmareFrameCustomizeId": part["knightmareFrameCustomizeId"],
    "knightmareFrameSkillLevel": 1,
    "locked": bool(part.get("locked")),
    "revision": 0,
    "revisionClass": 1,
    "selected": selected,
    "strength": part.get("strength", 0),
    "userKnightmareFrameCustomizeId": new_row_id(),
    "userKnightmareFrameId": user_kmf_id,
  }


def game_user(
  user: Json,
  card: Json,
  user_card_id: str,
  part_ids: list[tuple[int, str]],
  background: int,
  levels: list[Json],
  created: str,
) -> Json:
  """gameUser with the first card on the menu and the first KMF at home."""
  fixed = rules.current().fixed_user
  # The account last logged in yesterday, so its first menu page is a login.
  last_login = (
    (datetime.now(JAPAN) - timedelta(days=1))
    .replace(hour=0, minute=0, second=0, microsecond=0)
    .isoformat()
  )
  home: dict[str, Any] = {}
  for i in range(1, 7):
    master_id, user_id = part_ids[i - 1] if i <= len(part_ids) else (0, "")
    home[f"home_knightmare_frame_customize_id{i}"] = master_id
    home[f"home_user_knightmare_frame_customize_id{i}"] = user_id
  return GameUser(
    announcement_view_at=created,
    background_group_id=background,
    birth_day=1,
    birth_month=1,
    cleared_native_cache_at="",
    close_functions="",
    comment="",
    continuous_login_day_count=0,
    created_at=created,
    emblem_id=fixed.emblem,
    experience=levels[fixed.rank - 1]["experience"],
    favorite_user_card_id=user_card_id,
    force_top_transition=False,
    free_gacha_at="",
    guild_greeting_at="",
    guild_id="",
    guild_member_id="",
    last_access_date=created,
    last_login_date=last_login,
    login_bonus_birthday_get_at="",
    login_bonus_comeback_get_at="",
    login_bonus_comeback_get_day=0,
    login_bonus_comeback_limit_at="",
    login_bonus_comeback_pattern="",
    login_bonus_count=0,
    login_bonus_get_at=created,
    login_bonus_pattern="",
    login_bonus_pattern_set_at="",
    login_bonus_start_dash_get_at="",
    login_bonus_start_dash_get_day=0,
    login_bonus_start_dash_pattern="",
    login_bonus_total_get_at="",
    login_bonus_total_get_day=0,
    login_day_count=fixed.login_day_count,
    max_sortie_count=1,
    my_page_card=card,
    my_page_card_id=card["cardId"],
    name=fixed.name,
    password_notice=False,
    player_id=str(random.randrange(100_000_000, 1_000_000_000)),
    rank=fixed.rank,
    received_guild_greeting_reward_at="",
    second_last_login_date=last_login,
    sex="MALE",
    sortie_count=0,
    sortie_started_at="",
    subscription_free_trial_count=0,
    total_exp_for_current_level=levels[fixed.rank - 1]["experience"],
    total_exp_for_next_level=levels[fixed.rank]["experience"],
    use_money_daily_ap_cure_count=0,
    used_player_skill_at="",
    user_id=user["id"],
    user_review_status="",
    **home,
  ).model_dump(by_alias=True)


def minimal_account(
  user: Json, master: Path
) -> tuple[dict[str, Json], dict[str, dict[str, Json]]]:
  """(objects, rows) for Store.save_changes: {model: object}, {model: {key: row}}."""
  created = now()
  fixed = rules.current().fixed_user
  acp = rules.current().stamina
  cards = starter_cards(load(master, "cardList"))
  user_cards = [user_card(card, created) for card in cards]
  kmfs = load(master, "knightmareFrameList")[: fixed.kmf_count]
  parts = load(master, "knightmareFrameCustomizeList")
  user_kmfs: list[Json] = []
  user_parts: list[Json] = []
  for kmf in kmfs:
    row = user_kmf(kmf, created)
    user_kmfs.append(row)
    own = sorted(
      (p for p in parts if p["knightmareFrameId"] == kmf["knightmareFrameId"]),
      key=lambda p: p.get("sortKey", 0),
    )
    for i, part in enumerate(own):
      user_parts.append(
        user_customize(part, row["userKnightmareFrameId"], created, i == 0)
      )
  background: int = load(master, "backgroundGroupList")[0]["backgroundGroupId"]
  deck = UserDeck(created_at=created, deck_type="MAIN1").model_dump(
    by_alias=True, exclude_none=True
  )
  for i, (card, kmf) in enumerate(zip(user_cards, user_kmfs, strict=False), 1):
    deck[f"userCardId{i}"] = card["userCardId"]
    deck[f"userKnightmareFrameId{i}"] = kmf["userKnightmareFrameId"]
  statuses = [
    UserStatus(
      check_period=acp.check_period if status_id == "ACP" else 0,
      checked_at=created,
      created_at=created,
      periodic_point=acp.periodic_point if status_id == "ACP" else 0,
      point=point,
      status_id=status_id,
    ).model_dump(by_alias=True)
    for status_id, point in fixed.statuses.items()
  ]
  arena: Json = {
    "arenaRank": "",
    "battleCount": 0,
    "createdAt": created,
    "defensePosition": "",
    "defensePositionEnterAt": "",
    "entryDate": "",
    "gimmickPosition": "",
    "lastPoint": 0,
    "maxBattleCount": 0,
    "point": 0,
    "searchCount": 0,
    "sex": "MALE",
    "strength": 0,
    "userArenaId": new_row_id(),
    **{f"userKnightmareFrameCustomizeId{i}": "" for i in range(1, 11)},
  }
  objects: dict[str, Json] = {
    "userArena": arena,
    "gameUser": game_user(
      user,
      cards[0],
      user_cards[0]["userCardId"],
      [
        (p["knightmareFrameCustomizeId"], p["userKnightmareFrameCustomizeId"])
        for p in user_parts[:1]  # the selected part of the first KMF
      ],
      background,
      load(master, "levelList"),
      created,
    ),
  }
  # Row keys as the models give them (numbers or text); stored as text.
  rows: dict[str, dict[Any, Json]] = {
    "userCardList": {c["userCardId"]: c for c in user_cards},
    "userCharaList": {
      c["charaId"]: {
        "bookmarkCostume": False,
        "charaId": c["charaId"],
        "createdAt": created,
      }
      for c in cards
    },
    "userCostumeList": {
      c["defaultCostumeId"]: {
        "costumeId": c["defaultCostumeId"],
        "createdAt": created,
      }
      for c in cards
      if c.get("defaultCostumeId")
    },
    "userKnightmareFrameList": {
      k["userKnightmareFrameId"]: k for k in user_kmfs
    },
    "userKnightmareFrameCustomizeList": {
      p["userKnightmareFrameCustomizeId"]: p for p in user_parts
    },
    # Every deck a real account has, MAIN1 filled, the rest empty (empty
    # slots left out, as the real server does).
    "userDeckList": {
      "MAIN1": deck,
      **{
        d: {"deckType": d, "createdAt": created}
        for d in [f"MAIN{i}" for i in range(2, 16)] + ["ARENA", "MULTI_FRONT"]
      },
    },
    "userStatusList": {s["statusId"]: s for s in statuses},
    "userBackgroundGroupList": {
      background: {"backgroundGroupId": background, "createdAt": created}
    },
    "userEmblemList": {
      fixed.emblem: {
        "createdAt": created,
        "emblemId": fixed.emblem,
        "userId": user["id"],
      }
    },
    # The quests that follow are opened when a page reads them.
    "userQuestList": {
      q: quests.cleared_row(q, created)
      for q in (
        quests.cleared_with_requirements(fixed.cleared_up_to)
        if quests.enabled()
        else [fixed.cleared_up_to]
      )
    },
    "userItemList": {
      i: {
        "itemId": i,
        "environmentId": "COMMON",
        "quantity": n,
        "total": 0,
        "createdAt": created,
      }
      for i, n in fixed.items.items()
    },
    "userCardAttributeRankList": {
      a: {
        "attribute": a,
        "createdAt": created,
        "exp": 0,
        "level": 1,
        "nextCardAttributeRank": {"exp": 1, "id": 2},
      }
      for a in ATTRIBUTES
    },
  }
  return objects, {
    model: {str(key): row for key, row in by_key.items()}
    for model, by_key in rows.items()
  }
