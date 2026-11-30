// Generated once from local/work/server/offline/model_schemas.json (field names and types
// of the cached page responses) and the fixed user's account (field order, null
// values, models the cache never showed). Edit by hand from now on.
//
// A field the data shows missing in some rows is `Option` and left out when
// None; a field the data shows as null is `Option` and written as null.
// `Value` marks what is untyped: embedded master rows and types never seen.

use indexmap::IndexMap;
use serde::{Deserialize, Serialize};
use serde_json::Value;

use serde_with::{NoneAsEmptyString, serde_as};

use super::{IntKey, Table};
use crate::RowId;

/// The `user` object.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct User {
  pub birth_day: String,
  pub chapter_id: i64,
  pub created_at: String,
  pub external_platform: String,
  pub id: RowId,
  pub identity_provider: String,
  pub model: String,
  pub monthly_purchase: i64,
  pub os: String,
  pub part_id: i64,
  pub platform: String,
  pub purchase_at: String,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub relink: Option<bool>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub sns_user_id: Option<String>,
  pub start_dash_campaign_expired_at: String,
  pub start_dash_gacha_expired_at: String,
  pub start_dash_login_bonus_expired_at: String,
  /// Only null was seen; the type is the Python model's or a guess.
  pub tutorial_id: Option<String>,
  pub total_purchase: i64,
  pub transfer_id: String,
}

/// The `userArena` object.
#[serde_as]
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserArena {
  pub arena_rank: String,
  pub battle_count: i64,
  pub created_at: String,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub defense_position: Option<String>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub defense_position_enter_at: Option<String>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub entry_date: Option<String>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub gimmick_position: Option<String>,
  pub last_point: i64,
  pub max_battle_count: i64,
  pub point: i64,
  pub search_count: i64,
  pub sex: String,
  pub strength: i64,
  pub user_arena_id: RowId,
  #[serde_as(as = "Option<NoneAsEmptyString>")]
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_customize_id1: Option<Option<RowId>>,
  #[serde_as(as = "Option<NoneAsEmptyString>")]
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_customize_id2: Option<Option<RowId>>,
  #[serde_as(as = "Option<NoneAsEmptyString>")]
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_customize_id3: Option<Option<RowId>>,
  #[serde_as(as = "Option<NoneAsEmptyString>")]
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_customize_id4: Option<Option<RowId>>,
  #[serde_as(as = "Option<NoneAsEmptyString>")]
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_customize_id5: Option<Option<RowId>>,
  #[serde_as(as = "Option<NoneAsEmptyString>")]
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_customize_id6: Option<Option<RowId>>,
  #[serde_as(as = "Option<NoneAsEmptyString>")]
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_customize_id7: Option<Option<RowId>>,
  #[serde_as(as = "Option<NoneAsEmptyString>")]
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_customize_id8: Option<Option<RowId>>,
  #[serde_as(as = "Option<NoneAsEmptyString>")]
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_customize_id9: Option<Option<RowId>>,
  #[serde_as(as = "Option<NoneAsEmptyString>")]
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_customize_id10: Option<Option<RowId>>,
}

/// The `gameUser` object.
#[serde_as]
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct GameUser {
  pub announcement_view_at: String,
  pub background_group_id: i64,
  pub birth_day: i64,
  pub birth_month: i64,
  pub cleared_native_cache_at: String,
  pub close_functions: String,
  pub comment: String,
  pub continuous_login_day_count: i64,
  pub created_at: String,
  pub emblem_id: i64,
  pub experience: i64,
  pub favorite_user_card_id: RowId,
  pub force_top_transition: bool,
  pub free_gacha_at: String,
  pub guild_greeting_at: String,
  pub guild_id: String,
  pub guild_member_id: String,
  #[serde(
    default,
    skip_serializing_if = "Option::is_none",
    with = "::serde_with::rust::double_option"
  )]
  pub home_bgm_item_id: Option<Option<String>>,
  pub home_knightmare_frame_customize_id1: i64,
  pub home_knightmare_frame_customize_id2: i64,
  pub home_knightmare_frame_customize_id3: i64,
  pub home_knightmare_frame_customize_id4: i64,
  pub home_knightmare_frame_customize_id5: i64,
  pub home_knightmare_frame_customize_id6: i64,
  #[serde_as(as = "NoneAsEmptyString")]
  pub home_user_knightmare_frame_customize_id1: Option<RowId>,
  #[serde_as(as = "NoneAsEmptyString")]
  pub home_user_knightmare_frame_customize_id2: Option<RowId>,
  #[serde_as(as = "NoneAsEmptyString")]
  pub home_user_knightmare_frame_customize_id3: Option<RowId>,
  #[serde_as(as = "NoneAsEmptyString")]
  pub home_user_knightmare_frame_customize_id4: Option<RowId>,
  #[serde_as(as = "NoneAsEmptyString")]
  pub home_user_knightmare_frame_customize_id5: Option<RowId>,
  #[serde_as(as = "NoneAsEmptyString")]
  pub home_user_knightmare_frame_customize_id6: Option<RowId>,
  pub last_access_date: String,
  pub last_login_date: String,
  pub login_bonus_birthday_get_at: String,
  pub login_bonus_comeback_get_at: String,
  pub login_bonus_comeback_get_day: i64,
  pub login_bonus_comeback_limit_at: String,
  pub login_bonus_comeback_pattern: String,
  pub login_bonus_count: i64,
  pub login_bonus_get_at: String,
  pub login_bonus_pattern: String,
  pub login_bonus_pattern_set_at: String,
  pub login_bonus_start_dash_get_at: String,
  pub login_bonus_start_dash_get_day: i64,
  pub login_bonus_start_dash_pattern: String,
  pub login_bonus_total_get_at: String,
  pub login_bonus_total_get_day: i64,
  pub login_day_count: i64,
  pub max_sortie_count: i64,
  /// An embedded master row: untyped for now.
  pub my_page_card: Value,
  pub my_page_card_id: i64,
  pub name: String,
  pub password_notice: bool,
  pub player_id: String,
  pub rank: i64,
  pub received_guild_greeting_reward_at: String,
  pub second_last_login_date: String,
  pub sex: String,
  pub sortie_count: i64,
  pub sortie_started_at: String,
  pub subscription_free_trial_count: i64,
  pub total_exp_for_current_level: i64,
  pub total_exp_for_next_level: i64,
  pub use_money_daily_ap_cure_count: i64,
  pub used_player_skill_at: String,
  pub user_id: RowId,
  pub user_review_status: String,
}

/// One element of `UserCard::bonus_list`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserCardBonusItem {
  pub bonus_id: i64,
  pub description: String,
  pub parameter: String,
  pub r#type: String,
}

/// One row of `userCardList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserCard {
  pub avoid_rate: i64,
  pub block_num: i64,
  pub bonds_level: i64,
  pub bonds_point: i64,
  pub bonus_list: Vec<UserCardBonusItem>,
  pub card_id: i64,
  pub card_skill_level1: i64,
  pub card_skill_level2: i64,
  pub card_skill_locked1: bool,
  pub card_skill_locked2: bool,
  pub cost: i64,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub costume_id: Option<i64>,
  pub created_at: String,
  pub defense_adjust: i64,
  pub expedition_dead_flg: bool,
  #[serde(
    default,
    skip_serializing_if = "Option::is_none",
    with = "::serde_with::rust::double_option"
  )]
  pub expedition_hp: Option<Option<i64>>,
  #[serde(
    default,
    skip_serializing_if = "Option::is_none",
    with = "::serde_with::rust::double_option"
  )]
  pub expedition_hp_of_default: Option<Option<i64>>,
  #[serde(
    default,
    skip_serializing_if = "Option::is_none",
    with = "::serde_with::rust::double_option"
  )]
  pub expedition_hp_of_passive_rise: Option<Option<i64>>,
  pub experience: i64,
  pub far_attack_adjust: i64,
  pub far_attack_interval: i64,
  pub far_hit_accuracy: i64,
  pub favorite: bool,
  pub hp: i64,
  pub is_archive_new: bool,
  pub is_new: bool,
  pub lb_count: i64,
  pub level: i64,
  pub near_attack_adjust: i64,
  pub near_attack_interval: i64,
  pub near_hit_accuracy: i64,
  pub relocation_time: i64,
  pub revision: i64,
  pub revision_class: i64,
  pub strength: i64,
  pub unlocked_feature_id_list: Vec<i64>,
  pub user_card_id: RowId,
}

/// One row of `userCharaList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserChara {
  pub bookmark_costume: bool,
  pub chara_id: i64,
  pub created_at: String,
}

/// One row of `userCostumeList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserCostume {
  pub costume_id: i64,
  pub created_at: String,
}

/// One row of `userKnightmareFrameList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserKnightmareFrame {
  pub created_at: String,
  pub expedition_dead_flg: bool,
  pub favorite: bool,
  pub first: bool,
  pub is_in_storage: bool,
  pub is_new: bool,
  pub knightmare_frame_id: i64,
  pub protection: bool,
  pub skill_point: i64,
  pub use_custom_color: bool,
  pub user_knightmare_frame_id: RowId,
}

/// One row of `userKnightmareFrameCustomizeList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserKnightmareFrameCustomize {
  pub attack: i64,
  pub attack_type: String,
  pub attack_type_description: String,
  pub block_num: i64,
  /// Element type never seen: untyped.
  pub bonus_list: Vec<Value>,
  pub cost: i64,
  pub created_at: String,
  pub defense: i64,
  pub knightmare_frame_customize_id: i64,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub knightmare_frame_skill_level: Option<i64>,
  pub locked: bool,
  pub revision: i64,
  pub revision_class: i64,
  pub selected: bool,
  pub strength: i64,
  pub user_knightmare_frame_customize_id: RowId,
  pub user_knightmare_frame_id: RowId,
}

/// One row of `userDeckList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserDeck {
  pub created_at: String,
  pub deck_type: String,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id1: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_id1: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id2: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_id2: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id3: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_id3: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id4: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_id4: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id5: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_id5: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id6: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_id6: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id7: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_id7: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id8: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_id8: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id9: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_id9: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id10: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_id10: Option<RowId>,
}

/// One row of `userStatusList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserStatus {
  pub check_period: i64,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub checked_at: Option<String>,
  pub created_at: String,
  pub periodic_point: i64,
  pub point: i64,
  pub status_id: String,
}

/// One row of `userBackgroundGroupList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserBackgroundGroup {
  pub background_group_id: i64,
  pub created_at: String,
}

/// One row of `userEmblemList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserEmblem {
  pub created_at: String,
  pub emblem_id: i64,
  pub user_id: RowId,
}

/// One row of `userQuestList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserQuest {
  pub quest_id: i64,
  pub quest_status: String,
  pub best_quest_rank: String,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub cleared_at: Option<String>,
  pub created_at: String,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub cleared_mission1: Option<bool>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub cleared_mission2: Option<bool>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub cleared_mission3: Option<bool>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub is_new: Option<bool>,
  /// An embedded master row: untyped for now.
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub quest: Option<Value>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub reward_a_received_at: Option<String>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub reward_b_received_at: Option<String>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub reward_mission_complete_received_at: Option<String>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub reward_s_received_at: Option<String>,
}

/// One row of `userItemList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserItem {
  pub item_id: String,
  pub environment_id: String,
  pub quantity: i64,
  pub total: i64,
  pub created_at: String,
}

/// One row of `userCardAttributeRankList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserCardAttributeRank {
  pub attribute: String,
  pub created_at: String,
  pub exp: i64,
  pub level: i64,
  /// An embedded master row: untyped for now.
  pub next_card_attribute_rank: Value,
}

/// One row of `userCardLimitBreakList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserCardLimitBreak {
  pub card_id: i64,
  pub quantity: i64,
  pub created_at: String,
}

/// One row of `userGachaPointList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserGachaPoint {
  pub gacha_schedule_id: i64,
  pub point: i64,
  pub created_at: String,
}

/// One row of `userGachaKindList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserGachaKind {
  pub gacha_kind_id: i64,
  pub total_count: i64,
  pub stock_count: i64,
  pub created_at: String,
  /// An embedded master row: untyped for now.
  pub gacha_kind: Value,
}

/// One row of `userGachaGroupList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserGachaGroup {
  pub gacha_group_id: i64,
  pub count: i64,
  pub paid: i64,
  pub total_count: i64,
  pub daily_count: i64,
  pub weekly_count: i64,
  pub monthly_count: i64,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub recent_gacha_at: Option<String>,
  pub current_schedule_id: i64,
  pub reset_count: i64,
  pub created_at: String,
  pub card_ids: Vec<i64>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub card_id: Option<i64>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub parameter: Option<String>,
}

/// One row of `userKnightmareFrameKeyList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserKnightmareFrameKey {
  pub knightmare_frame_id: i64,
  pub quantity: i64,
  pub created_at: String,
}

/// One row of `userTrainingList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct UserTraining {
  pub training_room_id: i64,
  pub rarity_bonus1_lv: i64,
  pub rarity_bonus2_lv: i64,
  pub rarity_bonus3_lv: i64,
  pub rarity_bonus4_lv: i64,
  pub pilot_type_bonus_knight: i64,
  pub pilot_type_bonus_rook: i64,
  pub pilot_type_bonus_bishop: i64,
  pub pilot_type_bonus_queen: i64,
  pub pilot_type_bonus_king: i64,
  pub pilot_type_bonus_star: i64,
  pub status: String,
  pub opened: bool,
  pub created_at: String,
  /// Element type never seen: untyped.
  pub payed_reward_code_list: Vec<Value>,
  /// An embedded master row: untyped for now.
  pub training_room: Value,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub completion_status: Option<String>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub received_at: Option<String>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub scheduled_completion_time: Option<String>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub started_at: Option<String>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub time_type: Option<String>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id1: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id2: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id3: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id4: Option<RowId>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_id5: Option<RowId>,
}

/// One row of `presentHistoryList`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "camelCase", deny_unknown_fields)]
pub struct PresentHistory {
  pub id: RowId,
  pub present_type: String,
  pub quantity: i64,
  pub display_name: String,
  pub present_comment: String,
  pub created_at: String,
  /// Only null was seen; the type is the Python model's or a guess.
  pub expired_at: Option<String>,
  pub card_id: i64,
  pub received_at: String,
}

/// The row tables of an account, by model name. A table the server made
/// for a model not listed here lands in `other`, untyped.
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
pub struct Rows {
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_list: Option<Table<RowId, UserCard>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_chara_list: Option<Table<IntKey, UserChara>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_costume_list: Option<Table<IntKey, UserCostume>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_list: Option<Table<RowId, UserKnightmareFrame>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_customize_list:
    Option<Table<RowId, UserKnightmareFrameCustomize>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_deck_list: Option<Table<String, UserDeck>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_status_list: Option<Table<String, UserStatus>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_background_group_list: Option<Table<IntKey, UserBackgroundGroup>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_emblem_list: Option<Table<IntKey, UserEmblem>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_quest_list: Option<Table<IntKey, UserQuest>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_item_list: Option<Table<String, UserItem>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_attribute_rank_list:
    Option<Table<String, UserCardAttributeRank>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_card_limit_break_list: Option<Table<IntKey, UserCardLimitBreak>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_gacha_point_list: Option<Table<IntKey, UserGachaPoint>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_gacha_kind_list: Option<Table<IntKey, UserGachaKind>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_gacha_group_list: Option<Table<IntKey, UserGachaGroup>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_knightmare_frame_key_list:
    Option<Table<IntKey, UserKnightmareFrameKey>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub user_training_list: Option<Table<IntKey, UserTraining>>,
  #[serde(default, skip_serializing_if = "Option::is_none")]
  pub present_history_list: Option<Table<RowId, PresentHistory>>,
  #[serde(flatten)]
  pub other: IndexMap<String, IndexMap<String, Value>>,
}

impl Rows {
  /// The number of rows of every table that is present, by model name.
  pub fn counts(&self) -> Vec<(&str, usize)> {
    let mut counts = Vec::new();
    if let Some(table) = &self.user_card_list {
      counts.push(("userCardList", table.len()));
    }
    if let Some(table) = &self.user_chara_list {
      counts.push(("userCharaList", table.len()));
    }
    if let Some(table) = &self.user_costume_list {
      counts.push(("userCostumeList", table.len()));
    }
    if let Some(table) = &self.user_knightmare_frame_list {
      counts.push(("userKnightmareFrameList", table.len()));
    }
    if let Some(table) = &self.user_knightmare_frame_customize_list {
      counts.push((
        "userKnightmareFrameCustomizeList",
        table.len(),
      ));
    }
    if let Some(table) = &self.user_deck_list {
      counts.push(("userDeckList", table.len()));
    }
    if let Some(table) = &self.user_status_list {
      counts.push(("userStatusList", table.len()));
    }
    if let Some(table) = &self.user_background_group_list {
      counts.push(("userBackgroundGroupList", table.len()));
    }
    if let Some(table) = &self.user_emblem_list {
      counts.push(("userEmblemList", table.len()));
    }
    if let Some(table) = &self.user_quest_list {
      counts.push(("userQuestList", table.len()));
    }
    if let Some(table) = &self.user_item_list {
      counts.push(("userItemList", table.len()));
    }
    if let Some(table) = &self.user_card_attribute_rank_list {
      counts.push(("userCardAttributeRankList", table.len()));
    }
    if let Some(table) = &self.user_card_limit_break_list {
      counts.push(("userCardLimitBreakList", table.len()));
    }
    if let Some(table) = &self.user_gacha_point_list {
      counts.push(("userGachaPointList", table.len()));
    }
    if let Some(table) = &self.user_gacha_kind_list {
      counts.push(("userGachaKindList", table.len()));
    }
    if let Some(table) = &self.user_gacha_group_list {
      counts.push(("userGachaGroupList", table.len()));
    }
    if let Some(table) = &self.user_knightmare_frame_key_list {
      counts.push((
        "userKnightmareFrameKeyList",
        table.len(),
      ));
    }
    if let Some(table) = &self.user_training_list {
      counts.push(("userTrainingList", table.len()));
    }
    if let Some(table) = &self.present_history_list {
      counts.push(("presentHistoryList", table.len()));
    }
    counts.extend(
      self
        .other
        .iter()
        .map(|(name, table)| (name.as_str(), table.len())),
    );
    counts
  }
}
