"""The player's side of a battle: playerData (docs/35-battle-start-format.md),
built from the deck and the master lists.

Checked against the six captured battle starts (tests/test_battle_data.py,
2026-11-18): the pilots' battle stats are their userCardList rows, the KMFs'
the selected part's userKnightmareFrameCustomizeList row; everything else
(skills, effects, attack ranges, target logic, transformations) is in
cardList and knightmareFrameCustomizeList, nested, and is flattened into the
battle's lists here. Fields the master lists do not give are guesses, marked
below.
"""

from dataclasses import dataclass
from typing import Any

from offline_server.wire import Json, json_list, json_obj

# Master field names that the battle data names differently, per kind.
PILOT_SKILL = {
  "cardSkillId": "pilotSkillId",
  "cardSkillClass": "skillClass",
  "activateType": "skillActiveType",
  "activateTypeParameters": "skillActiveTypeParameters",
}
PILOT_FEATURE = {
  "cardFeatureSkillId": "pilotFeatureSkillId",
  "cardSkillClass": "pilotFeatureSkillClass",
}
KMF_SKILL = {
  "knightmareFrameSkillId": "knightmareSkillId",
  "knightmareFrameSkillClass": "skillClass",
  "activateType": "skillActiveType",
  "activateTypeParameters": "skillActiveTypeParameters",
}
KMF_FEATURE: dict[str, str] = {}
AFFECTOR = {
  "affiliationTargetType": "affiliationType",
  "loopEffect": "loopEffectFileName",
}
# Pilot skills: 1 and 2 are the card's, 3 to 5 extra effects of one of them.
PILOT_SKILLS = 5
KMF_FEATURES = 5
# playerAttributeRankData field per pilot type.
RANK_FIELDS = {
  "KNIGHT": "knightRankLv",
  "ROOK": "rookRankLv",
  "BISHOP": "bishopRankLv",
  "QUEEN": "queenRankLv",
  "KING": "kingRankLv",
  "STAR": "starRankLv",
}


@dataclass
class Master:
  """The master lists playerData is built from, by id."""

  cards: dict[int, Json]
  parts: dict[int, Json]
  kmfs: dict[int, Json]
  charas: dict[int, Json]
  code_groups: dict[int, Json]


@dataclass
class Unit:
  """One deck slot: the pilot's card row, the KMF row and its selected
  part's row."""

  card: Json
  kmf: Json
  part: Json


def ids(text: object) -> list[int]:
  """ "945,501" as [945, 501]."""
  return [int(x) for x in str(text or "").split(",") if x.strip()]


class Collector:
  """The lists shared by all units, each entry once, in first-seen order."""

  def __init__(self, master: Master) -> None:
    self.master = master
    self.pilot_skills: dict[int, Json] = {}
    self.pilot_features: dict[int, Json] = {}
    self.pilot_feature_list: list[Json] = []
    self.kmf_skills: dict[int, Json] = {}
    self.kmf_features: dict[int, Json] = {}
    self.affectors: dict[int, Json] = {}
    self.ranges: dict[int, Json] = {}
    self.priorities: dict[int, Json] = {}
    self.code_groups: dict[int, Json] = {}
    self.transforms: dict[int, Json] = {}

  def skill(
    self, into: dict[int, Json], skill: Json, renames: dict[str, str]
  ) -> int:
    """Add a master skill (flattened, its effects and range collected);
    returns its id."""
    flat: Json = {
      renames.get(k, k): v
      for k, v in skill.items()
      if not isinstance(v, (dict, list))
    }
    skill_id: int = next(iter(flat.values()))
    if skill_id in into:
      return skill_id
    into[skill_id] = flat
    for key, value in skill.items():
      if key.startswith("affector") and isinstance(value, dict):
        self.affector(value)  # pyright: ignore[reportUnknownArgumentType]
      elif key.endswith("ExcludeAffectorCodeGroupId"):
        self.code_group(value)
    self.range(skill.get("attackRange"))
    return skill_id

  def affector(self, affector: Json) -> None:
    if affector["affectorId"] in self.affectors:
      return
    detail: Json = affector.get("affectorDetail") or {}
    out: Json = {}
    for key, value in affector.items():
      if key == "affectorDetail":
        out["affectorCode"] = detail.get("affectorCode")
        out["parameterNum"] = detail.get("parameterNum")
        out["integerOrDecimal"] = str(detail.get("integerOrDecimal")).split(",")
        out["unit"] = str(detail.get("unit", ",")).split(",")
      elif not isinstance(value, (dict, list)) and key != "affectorDetailId":
        out[AFFECTOR.get(key, key)] = value
    self.affectors[affector["affectorId"]] = out
    self.priority(affector.get("priority"))

  def priority(self, priority: Json | None) -> None:
    if priority and priority["priorityId"] not in self.priorities:
      self.priorities[priority["priorityId"]] = {
        "priorityId": priority["priorityId"],
        "higherLogicCode": priority["code"],
        "higherLogicDescription": priority.get("description", ""),
      }

  def range(self, attack_range: Json | None) -> None:
    if attack_range and attack_range["attackRangeId"] not in self.ranges:
      self.ranges[attack_range["attackRangeId"]] = {
        "attackRangeId": attack_range["attackRangeId"],
        "attackRangeJson": attack_range["attackRange"],
        "viewOffsetX": attack_range.get("viewOffsetX", 0),
        "viewOffsetY": attack_range.get("viewOffsetY", 0),
      }

  def code_group(self, group_id: object) -> None:
    group = self.master.code_groups.get(group_id) if group_id else None  # pyright: ignore[reportArgumentType]
    if group is not None:
      self.code_groups.setdefault(group["affectorCodeGroupId"], group)

  def kmf_feature_skills(self, part: Json) -> None:
    for i in range(1, KMF_FEATURES + 1):
      skill = part.get(f"knightmareFrameFeatureSkill{i}")
      if skill:
        self.skill(self.kmf_features, skill, KMF_FEATURE)

  def transform(self, frame: Json, base: Json) -> None:
    """A transformation of a part (transformDetailData). Its skill: the
    base part's transformKnightmareSkill for its own transformation, else
    the transformed part's skill (a guess for weapon changes)."""
    detail_id = frame["transformKnightmareFrameId"]
    if detail_id in self.transforms:
      return
    target = self.master.parts.get(frame["knightmareFrameCustomizeId"], {})
    if base.get("transformKnightmareFrameId") == detail_id and base.get(
      "transformKnightmareSkill"
    ):
      skill_id = self.skill(
        self.kmf_skills, base["transformKnightmareSkill"], KMF_SKILL
      )
    elif target.get("knightmareFrameSkill"):
      skill_id = self.skill(
        self.kmf_skills, target["knightmareFrameSkill"], KMF_SKILL
      )
    else:
      skill_id = None
    self.kmf_feature_skills(frame)
    self.range(frame.get("attackRange"))
    self.code_group(frame.get("invalidateAffectorCodeGroupId"))
    out: Json = {
      "id": detail_id,
      "knightmareId": frame["knightmareFrameCustomizeId"],
      "knightmareName": frame.get("knightmareFrameName"),
    }
    for i in range(1, KMF_FEATURES + 1):
      if frame.get(f"kmfFeatureSkillId{i}"):
        out[f"kmfFeatureSkillId{i}"] = frame[f"kmfFeatureSkillId{i}"]
    out.update(
      targetNum=frame.get("attackType"),
      attackRangeId=frame.get("attackRangeId"),
      knightmareSkillId=skill_id,
      invalidateAffectorCodeGroupId=frame.get("invalidateAffectorCodeGroupId"),
      moveType=frame.get("moveType"),
      attackMethodType=frame.get("attackMethodType"),
    )
    for i in range(1, 4):
      change = frame.get(f"weaponChangeTransformKnightmareFrameId{i}")
      if change:
        out[f"weaponChangeTransformDetailId{i}"] = change
    self.transforms[detail_id] = {k: v for k, v in out.items() if v is not None}


def dedicated(c: Collector, unit: Unit) -> bool:
  """The pilot flies one of their own KMFs (the card's combination list):
  every skill of both is one level higher (verified, 8 pairs of 2026-11-14
  to 16)."""
  card = c.master.cards[unit.card["cardId"]]
  combination: list[int] = card.get("combinationKnightmareFrameIdList") or []
  return unit.kmf["knightmareFrameId"] in combination


def pilot_status(c: Collector, unit: Unit) -> Json:
  row = unit.card
  card = c.master.cards[row["cardId"]]
  bonus = int(dedicated(c, unit))
  chara = c.master.charas.get(card["charaId"], {})
  lb: int = row.get("lbCount", 0)
  out: Json = {
    "userPilotId": row["userCardId"],
    "userKnightmareId": unit.kmf["userKnightmareFrameId"],
    "level": row["level"],
    "maxLevel": card["rarity"]["maxCardLevelList"][lb],
    "awakeRankFrameNo": row.get("revisionClass", 0),
    "pilotId": card["cardId"],
    "charaId": card["charaId"],
    "heroFlag": card.get("heroFlag", False),
    "charaName": chara.get("fullName", ""),
    "nickname": card.get("name", ""),
    "enShortName": chara.get("enShortName", ""),
    "sex": chara.get("sex", ""),
    "rarity": card["rarity"]["rarityNum"],
    "priorityId": card.get("priorityId"),
    "sortieCost": row["cost"],
    "maxBlockingCount": row["blockNum"],
    "attribute": card.get("attribute"),
    "hp": row["hp"],
    "nearAttackAdjust": row["nearAttackAdjust"],
    "farAttackAdjust": row["farAttackAdjust"],
    "nearAttackAccuracy": row["nearHitAccuracy"],
    "farAttackAccuracy": row["farHitAccuracy"],
    "nearAttackIntervalMilliSeconds": row["nearAttackInterval"],
    "farAttackIntervalMilliSeconds": row["farAttackInterval"],
    "defenseAdjust": row["defenseAdjust"],
    "avoidance": row["avoidRate"],
    "relocationTime": row["relocationTime"],
    "getInDedicatedKnightmareFrame": bool(bonus),
  }
  c.priority(card.get("priority"))
  names: dict[str, int] = {}
  for i in range(1, PILOT_SKILLS + 1):
    skill = card.get(f"cardSkill{i}")
    if not skill:
      continue
    out[f"pilotSkillId{i}"] = c.skill(c.pilot_skills, skill, PILOT_SKILL)
    if i <= 2:
      names.setdefault(skill.get("name", ""), i)
      out[f"pilotSkillLevel{i}"] = row.get(f"cardSkillLevel{i}", 1) + bonus
    else:
      # Extra effects belong to the card skill of the same name.
      out[f"pilotSkillLevel{i}"] = 1
      out[f"pilotSkillParentIndex{i}"] = names.get(skill.get("name", ""), 1)
  for i in (1, 2):
    out[f"pilotSkillLocked{i}"] = row.get(f"cardSkillLocked{i}", False)
  boosts: list[Json] = json_list(json_obj(card, "cardLevelBonus"), "boostList")
  for bonus in boosts:
    if bonus["boostCode"] == "CARD_SKILL_UNLOCK":
      out[f"pilotSkillUnlockLevel{bonus['value']}"] = bonus["level"]
  out["affiliation"] = ids(card.get("affiliationIds"))
  features: dict[int, Json] = {
    f["cardFeatureId"]: f for f in json_list(card, "cardFeatureList")
  }
  unlocked: list[int] = json_list(row, "unlockedFeatureIdList")
  out["pilotFeatureSkillIds"] = [
    c.skill(c.pilot_features, features[f]["cardFeatureSkill"], PILOT_FEATURE)
    for f in unlocked
    if f in features
  ]
  # The battle lists each pilot's feature skills once per pilot (verified:
  # two pilots with 400011 give two entries).
  for skill_id in dict.fromkeys(out["pilotFeatureSkillIds"]):
    c.pilot_feature_list.append(c.pilot_features[skill_id])
  return out


def kmf_status(c: Collector, unit: Unit) -> Json:
  row = unit.part
  part = c.master.parts[row["knightmareFrameCustomizeId"]]
  kmf = c.master.kmfs.get(part["knightmareFrameId"], {})
  out: Json = {
    "userKnightmareId": unit.kmf["userKnightmareFrameId"],
    "awakeRankFrameNo": row.get("revisionClass", 0),
    "knightmareId": part["knightmareFrameCustomizeId"],
    "knightmareName": kmf.get("name", ""),
    "weaponName": part.get("name", ""),
    "targetNum": row.get("attackType") or part.get("attackType"),
    "targetNumDescription": row.get("attackTypeDescription")
    or part.get("attackTypeDescription"),
    "moveType": part.get("moveType"),
    "attackMethodType": part.get("attackMethodType"),
    "sortieCost": row["cost"],
    "maxBlockingCount": row["blockNum"],
    "attackRangeId": part.get("attackRangeId"),
    "attackPoint": row["attack"],
    "defensePoint": row["defense"],
    "moveSpeedMilliSeconds": part.get("moveSpeed"),
    "moveSpeedMilliSecondsWhenTurn": part.get("curveMoveSpeed"),
  }
  c.range(part.get("attackRange"))
  if part.get("knightmareFrameSkill"):
    out["knightmareSkillId"] = c.skill(
      c.kmf_skills, part["knightmareFrameSkill"], KMF_SKILL
    )
    out["knightmareSkillLevel"] = row.get("knightmareFrameSkillLevel", 1) + int(
      dedicated(c, unit)
    )
  for i in range(1, KMF_FEATURES + 1):
    if part.get(f"kmfFeatureSkillId{i}"):
      out[f"kmfFeatureSkillId{i}"] = part[f"kmfFeatureSkillId{i}"]
  c.kmf_feature_skills(part)
  out["affiliation"] = ids(kmf.get("affiliationIds"))
  out["isDefaultColor"] = not unit.kmf.get("useCustomColor", False)
  optional: dict[str, Any] = {
    "initialSortieWaitMilliSeconds": part.get("initialSortieWaitMilliSeconds"),
    "attackPriorityDescription": part.get(
      "additionalAttackPriorityDescription"
    ),
    "transformKnightmareId": part.get("transformKnightmareId"),
    "invalidateAffectorCodeGroupId": part.get("invalidateAffectorCodeGroupId"),
    "transformDetailId": part.get("transformKnightmareFrameId"),
  }
  if part.get("transformKnightmareSkill"):
    optional["transformKnightmareSkillId"] = c.skill(
      c.kmf_skills, part["transformKnightmareSkill"], KMF_SKILL
    )
  out.update({k: v for k, v in optional.items() if v is not None})
  c.code_group(part.get("invalidateAffectorCodeGroupId"))
  frames: list[Json] = part.get("allowTransformKnightmareFrameList") or []
  if part.get("transformKnightmareFrame"):
    frames = [part["transformKnightmareFrame"], *frames]
  for frame in frames:
    c.transform(frame, part)
  return out


def expedition_data(units: list[Unit]) -> Json:
  """playerData.expeditionData: the HP the pilots carry from the expedition
  stages before (verified on the captured starts), and the KMF skill points.
  A pilot without carried HP is listed by its ids only."""
  pilots: list[Json] = []
  for u in units:
    entry: Json = {
      "userPilotId": u.card["userCardId"],
      "userKnightmareId": u.kmf["userKnightmareFrameId"],
    }
    if u.card.get("expeditionHp") is not None:
      entry["hp"] = u.card["expeditionHp"]
      entry["hpOfDefault"] = u.card["expeditionHpOfDefault"]
      entry["hpOfPassiveRise"] = u.card["expeditionHpOfPassiveRise"]
    pilots.append(entry)
  return {
    "pilotStatusData": pilots,
    "knightmareStatusData": [
      {
        "userKnightmareId": u.kmf["userKnightmareFrameId"],
        "kmfSkillPoint": u.kmf.get("skillPoint", 0),
      }
      for u in units
    ],
  }


def player_data(
  master: Master,
  units: list[Unit],
  *,
  sex: str,
  ranks: dict[str, int],
  quest_row: Json | None,
  close_functions: list[str],
) -> Json:
  """playerData for a deck. ranks: pilot type to rank level; quest_row: the
  account's row of the quest (cleared, best rank)."""
  c = Collector(master)
  pilots = [pilot_status(c, u) for u in units]
  kmfs = [kmf_status(c, u) for u in units]
  cleared = quest_row is not None and quest_row["questStatus"] == "CLEARED"
  return {
    "isCleared": cleared,
    "clearRank": quest_row.get("bestQuestRank", "NONE")
    if quest_row
    else "NONE",
    "sex": sex,
    "playerMissionData": {
      f"isAchievedMission{i}": bool(
        quest_row and quest_row.get(f"clearedMission{i}")
      )
      for i in (1, 2, 3)
    },
    "playerAttributeRankData": {
      field: ranks.get(attribute, 1) for attribute, field in RANK_FIELDS.items()
    },
    "pilotStatusData": pilots,
    "knightmareStatusData": kmfs,
    "attackRangeData": list(c.ranges.values()),
    "priorityData": list(c.priorities.values()),
    "pilotSkillData": list(c.pilot_skills.values()),
    "pilotFeatureSkillData": c.pilot_feature_list,
    "knightmareSkillData": list(c.kmf_skills.values()),
    "knightmareFeatureSkillData": list(c.kmf_features.values()),
    "transformDetailData": list(c.transforms.values()),
    "affectorData": list(c.affectors.values()),
    "affectorCodeGroupData": list(c.code_groups.values()),
    "expeditionData": expedition_data(units),
    "multiFrontData": {
      "extraGimmickData": [],
      "extraGimmickRangeData": [],
      "extraUserGimmickData": [],
    },
    "closeFunction": close_functions,
    "usedPlayerSkill": False,
    "hasSubscription": False,
  }
