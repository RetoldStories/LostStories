//! The fixed user's account: a made-up test account picked from the master
//! lists and the rules (`rules/fixed-user.toml`, `rules/stamina.toml`, with
//! the database's changes on top).
//!
//! This is a copy of the Python server's `seed.py` (`minimal_account`),
//! which stays the reference until the Python server goes: the test below
//! runs both on the real data and compares the accounts. Three pilots and
//! three KMFs with all their parts, a `MAIN1` deck, the statuses, an emblem,
//! the pilot ranks, a `gameUser` at the rules' rank and the main story
//! cleared up to the rules' quest, with every quest it needs.

use std::path::{Path, PathBuf};

use cgls_server_common::account::{
  self, Account, Rows, UserArena, UserBackgroundGroup, UserCard,
  UserCardAttributeRank, UserChara, UserCostume, UserDeck, UserEmblem,
  UserItem, UserKnightmareFrame, UserKnightmareFrameCustomize, UserQuest,
  UserStatus,
};
use cgls_server_common::{AccountId, RowId, now, yesterday};
use serde::Deserialize;
use serde_json::{Map, Value, json};
use uuid::Uuid;

type Object = Map<String, Value>;

/// The pilot types, each with a rank row.
const ATTRIBUTES: [&str; 6] =
  ["KING", "QUEEN", "ROOK", "BISHOP", "KNIGHT", "STAR"];

/// Card stats copied from the master card row into the account's card.
const CARD_STATS: [&str; 13] = [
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
];

/// The keys of a quest that name the quests it needs.
const REQUIRED: [&str; 2] = ["requiredQuestId", "previousOnlyStoryQuestId"];

/// The decks a real account has besides `MAIN1`; they stay empty.
const EMPTY_DECKS: [&str; 2] = ["ARENA", "MULTI_FRONT"];

#[derive(Debug, thiserror::Error)]
pub enum Error {
  #[error("{}: {source}", .path.display())]
  Io {
    path: PathBuf,
    source: std::io::Error,
  },

  #[error("{}: {source}", .path.display())]
  Json {
    path: PathBuf,
    source: serde_json::Error,
  },

  #[error("{}: {source}", .path.display())]
  Toml {
    path: PathBuf,
    source: toml::de::Error,
  },

  #[error("{}: the file name must be the id", .0.display())]
  ChangeName(PathBuf),

  #[error("the rules of fixed-user or stamina: {0}")]
  Rules(toml::de::Error),

  #[error("{}: {reason}", .path.display())]
  Master { path: PathBuf, reason: String },

  #[error("rank {rank} needs levelList entries {rank} and {next}")]
  Level { rank: i64, next: i64 },

  #[error(transparent)]
  Account(#[from] account::Error),
}

/// Where the seed reads from.
pub struct Inputs<'a> {
  /// The saved master lists (`[content] master`).
  pub master: &'a Path,
  /// The default rules (`[content] rules`).
  pub rules: &'a Path,
  /// The database folder with our changes (`[database] path`).
  pub database: &'a Path,
  /// The quest definitions (`[content] quests`), if any.
  pub quests: Option<&'a Path>,
}

/// `rules/fixed-user.toml`.
#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
struct FixedUser {
  name: String,
  rank: i64,
  emblem: i64,
  card_count: usize,
  kmf_count: usize,
  statuses: indexmap::IndexMap<String, i64>,
  cleared_up_to: i64,
  login_day_count: i64,
  items: indexmap::IndexMap<String, i64>,
}

/// The two refill values of `rules/stamina.toml` the seed uses; the file's
/// other keys are the server's.
#[derive(Debug, Deserialize)]
struct Stamina {
  check_period: i64,
  periodic_point: i64,
}

/// A rules file with the database's change on top: tables key by key, any
/// other value replaced.
fn rules_file(inputs: &Inputs, file: &str) -> Result<toml::Table, Error> {
  let read = |path: &Path| -> Result<Option<toml::Table>, Error> {
    match std::fs::read_to_string(path) {
      Ok(text) => {
        toml::from_str(&text)
          .map(Some)
          .map_err(|source| Error::Toml {
            path: path.to_path_buf(),
            source,
          })
      }
      Err(error) if error.kind() == std::io::ErrorKind::NotFound => Ok(None),
      Err(source) => Err(Error::Io {
        path: path.to_path_buf(),
        source,
      }),
    }
  };
  let path = inputs.rules.join(file);
  let mut table = read(&path)?.ok_or(Error::Io {
    path,
    source: std::io::ErrorKind::NotFound.into(),
  })?;
  if let Some(change) = read(&inputs.database.join("rules").join(file))? {
    merge(&mut table, change);
  }
  Ok(table)
}

fn merge(table: &mut toml::Table, change: toml::Table) {
  for (key, value) in change {
    if let (Some(toml::Value::Table(old)), toml::Value::Table(new)) =
      (table.get_mut(&key), &value)
    {
      merge(old, new.clone());
      continue;
    }
    table.insert(key, value);
  }
}

/// A saved master list.
fn master_list(inputs: &Inputs, name: &str) -> Result<Vec<Object>, Error> {
  let path = inputs.master.join(format!("{name}.json"));
  let bytes = std::fs::read(&path).map_err(|source| Error::Io {
    path: path.clone(),
    source,
  })?;
  serde_json::from_slice(&bytes).map_err(|source| Error::Json {
    path,
    source,
  })
}

/// A master list with the database's changes to its entries (`pilots/<id>.toml`
/// for `cardList`, `kmfs/<id>.toml` for `knightmareFrameCustomizeList`) put
/// over the saved rows.
fn changed_list(
  inputs: &Inputs,
  name: &str,
  folder: &str,
  id_field: &str,
) -> Result<Vec<Object>, Error> {
  let mut rows = master_list(inputs, name)?;
  let dir = inputs.database.join(folder);
  let mut files: Vec<PathBuf> = std::fs::read_dir(&dir)
    .into_iter()
    .flatten()
    .filter_map(Result::ok)
    .map(|entry| entry.path())
    .filter(|path| path.extension().is_some_and(|ext| ext == "toml"))
    .collect();
  files.sort();
  for path in files {
    let id: i64 = path
      .file_stem()
      .and_then(|stem| stem.to_str())
      .and_then(|stem| stem.parse().ok())
      .ok_or_else(|| Error::ChangeName(path.clone()))?;
    let text = std::fs::read_to_string(&path).map_err(|source| Error::Io {
      path: path.clone(),
      source,
    })?;
    let change: toml::Table =
      toml::from_str(&text).map_err(|source| Error::Toml {
        path: path.clone(),
        source,
      })?;
    for row in rows
      .iter_mut()
      .filter(|row| row.get(id_field).and_then(Value::as_i64) == Some(id))
    {
      for (field, value) in &change {
        row.insert(
          field.clone(),
          serde_json::to_value(value).map_err(|source| Error::Json {
            path: path.clone(),
            source,
          })?,
        );
      }
    }
  }
  Ok(rows)
}

fn int(row: &Object, key: &str) -> Option<i64> {
  row.get(key).and_then(Value::as_i64)
}

fn flag(row: &Object, key: &str) -> bool {
  row.get(key).is_some_and(|value| match value {
    Value::Bool(flag) => *flag,
    Value::Null => false,
    Value::Number(number) => number.as_f64() != Some(0.0),
    Value::String(text) => !text.is_empty(),
    Value::Array(items) => !items.is_empty(),
    Value::Object(fields) => !fields.is_empty(),
  })
}

/// The first playable cards (those with a rarity) of different characters.
fn starter_cards(cards: &[Object], count: usize) -> Vec<&Object> {
  let mut charas = Vec::new();
  let mut picked = Vec::new();
  for card in cards {
    if picked.len() == count {
      break;
    }
    let chara = card.get("charaId");
    if card.contains_key("rarity") && !charas.contains(&chara) {
      picked.push(card);
      charas.push(chara);
    }
  }
  picked
}

/// Deserialize a row from a JSON object: the models refuse fields they do
/// not know and ask for the ones they need.
fn model<T: serde::de::DeserializeOwned>(
  value: Value,
  what: &str,
) -> Result<T, Error> {
  serde_json::from_value(value).map_err(|source| Error::Master {
    path: PathBuf::from(what),
    reason: source.to_string(),
  })
}

fn user_card(card: &Object, created: &str) -> Result<UserCard, Error> {
  let mut row = json!({
    "avoidRate": 0,
    "blockNum": 0,
    "bondsLevel": 1,
    "bondsPoint": 0,
    "bonusList": [],
    "cardId": card.get("cardId"),
    "cardSkillLevel1": 1,
    "cardSkillLevel2": 1,
    "cardSkillLocked1": card.get("cardSkillLocked1").unwrap_or(&json!(false)),
    "cardSkillLocked2": card.get("cardSkillLocked2").unwrap_or(&json!(true)),
    "cost": 0,
    "createdAt": created,
    "defenseAdjust": 0,
    "expeditionDeadFlg": false,
    "expeditionHp": null,
    "expeditionHpOfDefault": null,
    "expeditionHpOfPassiveRise": null,
    "experience": 0,
    "farAttackAdjust": 0,
    "farAttackInterval": 0,
    "farHitAccuracy": 0,
    "favorite": false,
    "hp": 0,
    "isArchiveNew": false,
    "isNew": false,
    "lbCount": 0,
    "level": 1,
    "nearAttackAdjust": 0,
    "nearAttackInterval": 0,
    "nearHitAccuracy": 0,
    "relocationTime": 0,
    "revision": 0,
    "revisionClass": 0,
    "strength": 0,
    "unlockedFeatureIdList": [],
    "userCardId": RowId::default(),
  });
  if let Some(costume) = card.get("defaultCostumeId").filter(|c| !c.is_null()) {
    row["costumeId"] = costume.clone();
  }
  for key in CARD_STATS {
    if let Some(value) = card.get(key) {
      row[key] = value.clone();
    }
  }
  model(row, "a pilot of cardList")
}

fn user_kmf(kmf: &Object, created: &str) -> Result<UserKnightmareFrame, Error> {
  model(
    json!({
      "createdAt": created,
      "expeditionDeadFlg": false,
      "favorite": false,
      "first": false,
      "isInStorage": false,
      "isNew": false,
      "knightmareFrameId": kmf.get("knightmareFrameId"),
      "protection": false,
      "skillPoint": 0,
      "useCustomColor": false,
      "userKnightmareFrameId": RowId::default(),
    }),
    "a KMF of knightmareFrameList",
  )
}

fn user_customize(
  part: &Object,
  user_kmf_id: &RowId,
  created: &str,
  selected: bool,
) -> Result<UserKnightmareFrameCustomize, Error> {
  let text = |key: &str| part.get(key).cloned().unwrap_or_else(|| json!(""));
  let number = |key: &str| part.get(key).cloned().unwrap_or_else(|| json!(0));
  model(
    json!({
      "attack": number("attack"),
      "attackType": text("attackType"),
      "attackTypeDescription": text("attackTypeDescription"),
      "blockNum": number("blockNum"),
      "bonusList": [],
      "cost": number("cost"),
      "createdAt": created,
      "defense": number("defense"),
      "knightmareFrameCustomizeId": part.get("knightmareFrameCustomizeId"),
      "knightmareFrameSkillLevel": 1,
      "locked": flag(part, "locked"),
      "revision": 0,
      "revisionClass": 1,
      "selected": selected,
      "strength": number("strength"),
      "userKnightmareFrameCustomizeId": RowId::default(),
      "userKnightmareFrameId": user_kmf_id,
    }),
    "a part of knightmareFrameCustomizeList",
  )
}

/// The quest and every quest it needs, directly or not, in id order.
fn cleared_with_requirements(
  quests: &std::collections::HashMap<i64, Object>,
  quest_id: i64,
) -> Vec<i64> {
  let mut seen = std::collections::BTreeSet::new();
  let mut todo = vec![quest_id];
  while let Some(id) = todo.pop() {
    if !seen.insert(id) {
      continue;
    }
    if let Some(quest) = quests.get(&id) {
      todo.extend(
        REQUIRED
          .iter()
          .filter_map(|key| int(quest, key))
          .filter(|needed| *needed != 0),
      );
    }
  }
  seen.into_iter().collect()
}

/// The quest definitions by id; none without the folder or its `quests.json`.
fn quest_definitions(
  folder: Option<&Path>,
) -> Result<Option<std::collections::HashMap<i64, Object>>, Error> {
  let Some(path) = folder.map(|folder| folder.join("quests.json")) else {
    return Ok(None);
  };
  if !path.is_file() {
    return Ok(None);
  }
  let bytes = std::fs::read(&path).map_err(|source| Error::Io {
    path: path.clone(),
    source,
  })?;
  let raw: Map<String, Value> =
    serde_json::from_slice(&bytes).map_err(|source| Error::Json {
      path: path.clone(),
      source,
    })?;
  Ok(Some(
    raw
      .into_iter()
      .filter_map(
        |(key, value)| match (key.parse(), value) {
          (Ok(id), Value::Object(quest)) => Some((id, quest)),
          _ => None,
        },
      )
      .collect(),
  ))
}

/// Put a table into the account's rows, as the file holds it (`rows` of the
/// typed account has no camelCase names, so nothing is typed on read). The
/// rows are the models', so a wrong field is caught when they are built.
fn put<K: ToString, V: serde::Serialize>(
  rows: &mut Rows,
  model: &str,
  entries: impl IntoIterator<Item = (K, V)>,
) {
  rows.other.insert(
    model.to_string(),
    entries
      .into_iter()
      .map(|(key, row)| {
        (
          key.to_string(),
          serde_json::to_value(row).expect("rows are plain data"),
        )
      })
      .collect(),
  );
}

/// A random player id of nine digits.
fn player_id() -> String {
  (100_000_000 + Uuid::new_v4().as_u128() % 900_000_000).to_string()
}

/// The fixed user's account, ready to write.
///
/// # Errors
///
/// When a rules file, a master list or the quest definitions cannot be
/// read, or a master row lacks what the account models need.
pub fn fixed_account(
  id: &AccountId,
  inputs: &Inputs,
) -> Result<Account, Error> {
  let fixed: FixedUser =
    toml::Value::Table(rules_file(inputs, "fixed-user.toml")?)
      .try_into()
      .map_err(Error::Rules)?;
  let stamina: Stamina =
    toml::Value::Table(rules_file(inputs, "stamina.toml")?)
      .try_into()
      .map_err(Error::Rules)?;
  let mut account = account::new_account(id);
  let user_id = account.objects.user.id.clone();
  let created = now();

  let card_list = changed_list(inputs, "cardList", "pilots", "cardId")?;
  let cards = starter_cards(&card_list, fixed.card_count);
  let user_cards = cards
    .iter()
    .map(|card| user_card(card, &created))
    .collect::<Result<Vec<_>, _>>()?;

  let kmf_list = master_list(inputs, "knightmareFrameList")?;
  let part_list = changed_list(
    inputs,
    "knightmareFrameCustomizeList",
    "kmfs",
    "knightmareFrameCustomizeId",
  )?;
  let mut user_kmfs = Vec::new();
  let mut user_parts = Vec::new();
  for kmf in kmf_list.iter().take(fixed.kmf_count) {
    let row = user_kmf(kmf, &created)?;
    let mut own: Vec<&Object> = part_list
      .iter()
      .filter(|part| {
        part.get("knightmareFrameId") == kmf.get("knightmareFrameId")
      })
      .collect();
    own.sort_by(|a, b| {
      let key = |part: &&Object| part.get("sortKey").and_then(Value::as_f64);
      key(a).unwrap_or(0.0).total_cmp(&key(b).unwrap_or(0.0))
    });
    for (index, part) in own.into_iter().enumerate() {
      user_parts.push(user_customize(
        part,
        &row.user_knightmare_frame_id,
        &created,
        index == 0,
      )?);
    }
    user_kmfs.push(row);
  }

  let background = master_list(inputs, "backgroundGroupList")?
    .first()
    .and_then(|row| int(row, "backgroundGroupId"))
    .ok_or_else(|| Error::Master {
      path: inputs.master.join("backgroundGroupList.json"),
      reason: "no background group".into(),
    })?;

  let mut deck = Map::new();
  deck.insert("createdAt".into(), json!(created));
  deck.insert("deckType".into(), json!("MAIN1"));
  for (slot, (card, kmf)) in user_cards.iter().zip(&user_kmfs).enumerate() {
    let slot = slot + 1;
    deck.insert(
      format!("userCardId{slot}"),
      json!(card.user_card_id),
    );
    deck.insert(
      format!("userKnightmareFrameId{slot}"),
      json!(kmf.user_knightmare_frame_id),
    );
  }
  let main_deck: UserDeck = model(Value::Object(deck), "the MAIN1 deck")?;

  let levels = master_list(inputs, "levelList")?;
  let experience = |rank: i64| {
    usize::try_from(rank - 1)
      .ok()
      .and_then(|index| levels.get(index))
      .and_then(|level| int(level, "experience"))
  };
  let (Some(current), Some(next)) = (
    experience(fixed.rank),
    experience(fixed.rank + 1),
  ) else {
    return Err(Error::Level {
      rank: fixed.rank,
      next: fixed.rank + 1,
    });
  };

  let mut home = Map::new();
  let selected = user_parts.first();
  for slot in 1..=6 {
    home.insert(
      format!("homeKnightmareFrameCustomizeId{slot}"),
      json!(
        selected.filter(|_| slot == 1).map_or(0, |part| part
          .knightmare_frame_customize_id)
      ),
    );
    home.insert(
      format!("homeUserKnightmareFrameCustomizeId{slot}"),
      json!(
        selected
          .filter(|_| slot == 1)
          .map_or(String::new(), |part| {
            part.user_knightmare_frame_customize_id.to_string()
          })
      ),
    );
  }
  let last_login = yesterday();
  let first_card = cards.first().ok_or_else(|| Error::Master {
    path: inputs.master.join("cardList.json"),
    reason: "no playable pilot".into(),
  })?;
  let mut game_user = json!({
    "announcementViewAt": created,
    "backgroundGroupId": background,
    "birthDay": 1,
    "birthMonth": 1,
    "clearedNativeCacheAt": "",
    "closeFunctions": "",
    "comment": "",
    "continuousLoginDayCount": 0,
    "createdAt": created,
    "emblemId": fixed.emblem,
    "experience": current,
    "favoriteUserCardId": user_cards[0].user_card_id,
    "forceTopTransition": false,
    "freeGachaAt": "",
    "guildGreetingAt": "",
    "guildId": "",
    "guildMemberId": "",
    "homeBgmItemId": null,
    "lastAccessDate": created,
    "lastLoginDate": last_login,
    "loginBonusBirthdayGetAt": "",
    "loginBonusComebackGetAt": "",
    "loginBonusComebackGetDay": 0,
    "loginBonusComebackLimitAt": "",
    "loginBonusComebackPattern": "",
    "loginBonusCount": 0,
    "loginBonusGetAt": created,
    "loginBonusPattern": "",
    "loginBonusPatternSetAt": "",
    "loginBonusStartDashGetAt": "",
    "loginBonusStartDashGetDay": 0,
    "loginBonusStartDashPattern": "",
    "loginBonusTotalGetAt": "",
    "loginBonusTotalGetDay": 0,
    "loginDayCount": fixed.login_day_count,
    "maxSortieCount": 1,
    "myPageCard": first_card,
    "myPageCardId": first_card.get("cardId"),
    "name": fixed.name,
    "passwordNotice": false,
    "playerId": player_id(),
    "rank": fixed.rank,
    "receivedGuildGreetingRewardAt": "",
    "secondLastLoginDate": last_login,
    "sex": "MALE",
    "sortieCount": 0,
    "sortieStartedAt": "",
    "subscriptionFreeTrialCount": 0,
    "totalExpForCurrentLevel": current,
    "totalExpForNextLevel": next,
    "useMoneyDailyApCureCount": 0,
    "usedPlayerSkillAt": "",
    "userId": user_id,
    "userReviewStatus": "",
  });
  if let (Value::Object(target), true) = (&mut game_user, !home.is_empty()) {
    target.extend(home);
  }
  let mut arena = json!({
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
    "userArenaId": RowId::default(),
  });
  for slot in 1..=10 {
    arena[format!("userKnightmareFrameCustomizeId{slot}")] = json!("");
  }
  let arena: UserArena = model(arena, "the arena entry")?;
  account.objects.user_arena = Some(arena);
  account.objects.game_user = Some(model(game_user, "gameUser")?);

  let rows = &mut account.rows;
  put(
    rows,
    "userCharaList",
    cards
      .iter()
      .filter_map(|card| int(card, "charaId"))
      .map(|chara| {
        (
          chara,
          UserChara {
            bookmark_costume: false,
            chara_id: chara,
            created_at: created.clone(),
          },
        )
      }),
  );
  put(
    rows,
    "userCostumeList",
    cards
      .iter()
      .filter(|card| flag(card, "defaultCostumeId"))
      .filter_map(|card| int(card, "defaultCostumeId"))
      .map(|costume| {
        (
          costume,
          UserCostume {
            costume_id: costume,
            created_at: created.clone(),
          },
        )
      }),
  );
  put(
    rows,
    "userCardList",
    user_cards
      .into_iter()
      .map(|card| (card.user_card_id.clone(), card)),
  );
  put(
    rows,
    "userKnightmareFrameList",
    user_kmfs.into_iter().map(|kmf| {
      (
        kmf.user_knightmare_frame_id.clone(),
        kmf,
      )
    }),
  );
  put(
    rows,
    "userKnightmareFrameCustomizeList",
    user_parts.into_iter().map(|part| {
      (
        part.user_knightmare_frame_customize_id.clone(),
        part,
      )
    }),
  );
  let mut decks = vec![("MAIN1".to_string(), main_deck)];
  for deck_type in (2..=15)
    .map(|number| format!("MAIN{number}"))
    .chain(EMPTY_DECKS.map(String::from))
  {
    let deck = model(
      json!({"deckType": deck_type, "createdAt": created}),
      "an empty deck",
    )?;
    decks.push((deck_type, deck));
  }
  put(rows, "userDeckList", decks);
  put(
    rows,
    "userStatusList",
    fixed.statuses.iter().map(|(status_id, point)| {
      let acp = status_id == "ACP";
      (
        status_id.clone(),
        UserStatus {
          check_period: if acp { stamina.check_period } else { 0 },
          checked_at: Some(created.clone()),
          created_at: created.clone(),
          periodic_point: if acp { stamina.periodic_point } else { 0 },
          point: *point,
          status_id: status_id.clone(),
        },
      )
    }),
  );
  put(
    rows,
    "userBackgroundGroupList",
    [(
      background,
      UserBackgroundGroup {
        background_group_id: background,
        created_at: created.clone(),
      },
    )],
  );
  put(
    rows,
    "userEmblemList",
    [(
      fixed.emblem,
      UserEmblem {
        created_at: created.clone(),
        emblem_id: fixed.emblem,
        user_id,
      },
    )],
  );
  // The quests that follow are opened when a page reads them.
  let cleared = match quest_definitions(inputs.quests)? {
    Some(quests) => cleared_with_requirements(&quests, fixed.cleared_up_to),
    None => vec![fixed.cleared_up_to],
  };
  put(
    rows,
    "userQuestList",
    cleared.into_iter().map(|quest| {
      (
        quest,
        UserQuest {
          quest_id: quest,
          quest_status: "CLEARED".into(),
          best_quest_rank: "NONE".into(),
          cleared_at: Some(created.clone()),
          created_at: created.clone(),
          cleared_mission1: None,
          cleared_mission2: None,
          cleared_mission3: None,
          is_new: None,
          quest: None,
          reward_a_received_at: None,
          reward_b_received_at: None,
          reward_mission_complete_received_at: None,
          reward_s_received_at: None,
        },
      )
    }),
  );
  put(
    rows,
    "userItemList",
    fixed.items.iter().map(|(item_id, quantity)| {
      (
        item_id.clone(),
        UserItem {
          item_id: item_id.clone(),
          environment_id: "COMMON".into(),
          quantity: *quantity,
          total: 0,
          created_at: created.clone(),
        },
      )
    }),
  );
  put(
    rows,
    "userCardAttributeRankList",
    ATTRIBUTES.iter().map(|attribute| {
      (
        (*attribute).to_string(),
        UserCardAttributeRank {
          attribute: (*attribute).to_string(),
          created_at: created.clone(),
          exp: 0,
          level: 1,
          next_card_attribute_rank: json!({"exp": 1, "id": 2}),
        },
      )
    }),
  );
  Ok(account)
}

#[cfg(test)]
mod tests {
  use std::collections::HashMap;

  use cgls_server_common::config;

  use super::*;
  use crate::bootstrap::tests::{python_available, run_python, server_dir};

  fn object(text: &str) -> Object {
    serde_json::from_str(text).unwrap()
  }

  /// A rules change replaces values and merges tables key by key, keeping
  /// the default's order.
  #[test]
  fn a_change_merges_tables_and_replaces_values() {
    let mut table: toml::Table =
      toml::from_str("a = 1\n[t]\nx = 1\ny = 2\n").unwrap();
    merge(
      &mut table,
      toml::from_str("a = [2]\n[t]\ny = 3\nz = 4\n").unwrap(),
    );
    assert_eq!(
      toml::to_string(&table).unwrap(),
      "a = [2]\n\n[t]\nx = 1\ny = 3\nz = 4\n"
    );
  }

  /// The cleared quests are the quest and what it needs, through both kinds
  /// of requirement, in id order.
  #[test]
  fn the_cleared_quests_include_every_requirement() {
    let quests: HashMap<i64, Object> = HashMap::from([
      (5, object(r#"{"requiredQuestId": 3}"#)),
      (
        3,
        object(r#"{"previousOnlyStoryQuestId": 1, "requiredQuestId": 0}"#),
      ),
      (1, object("{}")),
      (9, object("{}")),
    ]);
    assert_eq!(
      cleared_with_requirements(&quests, 5),
      [1, 3, 5]
    );
    assert_eq!(
      cleared_with_requirements(&quests, 7),
      [7]
    );
  }

  /// Ids and times are made fresh, so both accounts are compared after
  /// each id is replaced by the number of its first appearance and each
  /// time and player id by a word. Tables are visited in model order, their
  /// rows in table order, fields by name.
  fn canonical(account: &Value) -> Value {
    fn id_shaped(text: &str) -> bool {
      text.len() == 26
        && text
          .bytes()
          .all(|b| b"0123456789ABCDEFGHJKMNPQRSTVWXYZ".contains(&b))
    }

    fn time_shaped(text: &str) -> bool {
      text.len() >= 25
        && text.as_bytes()[4] == b'-'
        && text.as_bytes()[10] == b'T'
        && text.ends_with("+09:00")
    }

    fn walk(value: &Value, ids: &mut Vec<String>) -> Value {
      match value {
        Value::String(text) if id_shaped(text) => {
          let at = ids.iter().position(|id| id == text).unwrap_or_else(|| {
            ids.push(text.clone());
            ids.len() - 1
          });
          json!(format!("ID{at}"))
        }
        Value::String(text) if time_shaped(text) => json!("TIME"),
        Value::Array(items) => {
          Value::Array(items.iter().map(|item| walk(item, ids)).collect())
        }
        Value::Object(fields) => {
          let mut names: Vec<&String> = fields.keys().collect();
          names.sort();
          Value::Object(
            names
              .into_iter()
              .map(|name| {
                let seen = if name == "playerId" {
                  json!("PLAYER")
                } else {
                  walk(&fields[name], ids)
                };
                (name.clone(), seen)
              })
              .collect(),
          )
        }
        other => other.clone(),
      }
    }

    let mut ids = Vec::new();
    let objects = walk(&account["objects"], &mut ids);
    let mut models: Vec<&String> =
      account["rows"].as_object().unwrap().keys().collect();
    models.sort();
    let rows: Map<String, Value> = models
      .into_iter()
      .map(|model| {
        let table = account["rows"][model].as_object().unwrap();
        let entries = table
          .iter()
          .map(|(key, row)| {
            json!([walk(&json!(key), &mut ids), walk(row, &mut ids)])
          })
          .collect();
        (model.clone(), Value::Array(entries))
      })
      .collect();
    json!({"objects": objects, "rows": rows})
  }

  /// Where two values first differ, as a path with both values (so a failing
  /// test does not print two whole accounts).
  fn first_difference(
    left: &Value,
    right: &Value,
    path: &str,
  ) -> Option<String> {
    match (left, right) {
      (Value::Object(a), Value::Object(b)) => a
        .keys()
        .chain(b.keys())
        .find_map(|key| {
          first_difference(
            a.get(key).unwrap_or(&Value::Null),
            b.get(key).unwrap_or(&Value::Null),
            &format!("{path}.{key}"),
          )
        })
        .or_else(|| {
          (a.keys().collect::<std::collections::BTreeSet<_>>()
            != b.keys().collect())
          .then(|| {
            let only: Vec<_> = a
              .keys()
              .filter(|key| !b.contains_key(*key))
              .map(|key| format!("python only {key}"))
              .chain(
                b.keys()
                  .filter(|key| !a.contains_key(*key))
                  .map(|key| format!("rust only {key}")),
              )
              .collect();
            format!("{path}: {}", only.join(", "))
          })
        }),
      (Value::Array(a), Value::Array(b)) if a.len() == b.len() => {
        a.iter().zip(b).enumerate().find_map(|(i, (x, y))| {
          first_difference(x, y, &format!("{path}[{i}]"))
        })
      }
      _ if left == right => None,
      _ => Some(format!(
        "{path}: python {left} rust {right}"
      )),
    }
  }

  /// The Rust seed and the Python one on `inputs` must give the same
  /// account. `None` without Python or the real data.
  fn assert_same_as_python(inputs: &Inputs) -> Option<Account> {
    if !python_available() {
      eprintln!("skipped: no Python environment");
      return None;
    }
    let script = "import json, sys\nfrom pathlib import Path\n\
                  from offline_server import quests, rules, seed\n\
                  from offline_server.database import open_database\n\
                  master, rules_dir, database, quest_dir = map(Path, sys.argv[1:5])\n\
                  rules.configure(rules_dir, master, open_database('files', database))\n\
                  quests.configure(None if quest_dir.name == '-' else quest_dir)\n\
                  objects, rows = seed.minimal_account({'id': sys.argv[5]}, master)\n\
                  print(json.dumps({'objects': objects, 'rows': rows}, ensure_ascii=False))";
    let id = AccountId::fixed();
    let account = fixed_account(&id, inputs).unwrap();
    // The user object is the store's in Python; both seeds are given the
    // same user id so the references to it can be compared.
    let user_id = PathBuf::from(account.objects.user.id.as_str());
    let none = PathBuf::from("-");
    let printed = run_python(
      script,
      &[
        inputs.master,
        inputs.rules,
        inputs.database,
        inputs.quests.unwrap_or(&none),
        &user_id,
      ],
    );
    let python: Value = serde_json::from_str(&printed).unwrap();
    let mut rust = serde_json::to_value(&account).unwrap();
    rust["objects"]
      .as_object_mut()
      .unwrap()
      .shift_remove("user");
    let (python, rust) = (
      canonical(&python),
      canonical(&json!({"objects": rust["objects"], "rows": rust["rows"]})),
    );
    assert_eq!(
      first_difference(&python, &rust, "account"),
      None
    );
    Some(account)
  }

  fn real_inputs() -> Option<(config::Config, tempfile::TempDir)> {
    let config = config::load(&server_dir().join("server.toml")).ok()?;
    config
      .content
      .master
      .join("cardList.json")
      .is_file()
      .then(|| (config, tempfile::tempdir().unwrap()))
  }

  /// The real master lists, rules and quests.
  #[test]
  fn the_account_equals_the_python_one_on_the_real_data() {
    let Some((config, database)) = real_inputs() else {
      eprintln!("skipped: no server.toml or master lists");
      return;
    };
    let inputs = Inputs {
      master: &config.content.master,
      rules: &config.content.rules,
      database: database.path(),
      quests: config.content.quests.as_deref(),
    };
    if let Some(account) = assert_same_as_python(&inputs) {
      assert_eq!(
        account.rows.other["userCardList"].len(),
        3
      );
    }
  }

  /// The database's changes to the rules, a pilot and a KMF part reach the
  /// account in both.
  #[test]
  fn the_changes_of_the_database_reach_the_account() {
    let Some((config, database)) = real_inputs() else {
      eprintln!("skipped: no server.toml or master lists");
      return;
    };
    let write = |name: &str, text: &str| {
      let file = database.path().join(name);
      std::fs::create_dir_all(file.parent().unwrap()).unwrap();
      std::fs::write(file, text).unwrap();
    };
    write(
      "rules/fixed-user.toml",
      "name = \"Changed\"\nrank = 21\n[statuses]\nACP = 77\n[items]\nGACHA_TICKET = 7\nNEW_ITEM = 3\n",
    );
    write(
      "rules/stamina.toml",
      "periodic_point = 2\n",
    );
    let master = |name: &str| -> Vec<Object> {
      serde_json::from_slice(
        &std::fs::read(config.content.master.join(format!("{name}.json")))
          .unwrap(),
      )
      .unwrap()
    };
    let card = master("cardList")
      .into_iter()
      .find(|card| card.contains_key("rarity"))
      .unwrap();
    write(
      &format!("pilots/{}.toml", card["cardId"]),
      "hp = 4321\nstrength = 99\n",
    );
    let part = master("knightmareFrameCustomizeList").remove(0);
    write(
      &format!(
        "kmfs/{}.toml",
        part["knightmareFrameCustomizeId"]
      ),
      "attack = 5\n",
    );
    let inputs = Inputs {
      master: &config.content.master,
      rules: &config.content.rules,
      database: database.path(),
      quests: config.content.quests.as_deref(),
    };
    if let Some(account) = assert_same_as_python(&inputs) {
      let game_user = account.objects.game_user.unwrap();
      assert_eq!(
        (game_user.name.as_str(), game_user.rank),
        ("Changed", 21)
      );
      assert!(
        account.rows.other["userCardList"]
          .values()
          .any(|card| card["hp"] == 4321 && card["strength"] == 99)
      );
    }
  }
}
