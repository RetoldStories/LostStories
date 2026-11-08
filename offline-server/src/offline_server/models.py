"""Wire models for the per-account page models (generated once from the cached responses).

Field names and types come from `work/offline/model_schemas.json`, which records names and JSON types
of the cached page responses and never values. Python names are snake_case, the wire names are
camelCase aliases. Embedded master rows (`quest`, `myPageCard`, ...) are kept as plain dicts.
A field is optional when it was null or missing in some cached row.
"""
from typing import Any

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class User(BaseModel):
    """The `user` model."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    birth_day: str
    chapter_id: int
    created_at: str
    external_platform: str
    id: str
    identity_provider: str
    model: str
    monthly_purchase: int
    os: str
    part_id: int
    platform: str
    purchase_at: str
    relink: bool | None = None
    sns_user_id: str | None = None
    start_dash_campaign_expired_at: str
    start_dash_gacha_expired_at: str
    start_dash_login_bonus_expired_at: str
    total_purchase: int
    transfer_id: str


class GameUser(BaseModel):
    """The `gameUser` model."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    announcement_view_at: str
    background_group_id: int
    birth_day: int
    birth_month: int
    cleared_native_cache_at: str
    close_functions: str
    comment: str
    continuous_login_day_count: int
    created_at: str
    emblem_id: int
    experience: int
    favorite_user_card_id: str
    force_top_transition: bool
    free_gacha_at: str
    guild_greeting_at: str
    guild_id: str
    guild_member_id: str
    home_bgm_item_id: str | None = None
    home_knightmare_frame_customize_id1: int
    home_knightmare_frame_customize_id2: int
    home_knightmare_frame_customize_id3: int
    home_knightmare_frame_customize_id4: int
    home_knightmare_frame_customize_id5: int
    home_knightmare_frame_customize_id6: int
    home_user_knightmare_frame_customize_id1: str
    home_user_knightmare_frame_customize_id2: str
    home_user_knightmare_frame_customize_id3: str
    home_user_knightmare_frame_customize_id4: str
    home_user_knightmare_frame_customize_id5: str
    home_user_knightmare_frame_customize_id6: str
    last_access_date: str
    last_login_date: str
    login_bonus_birthday_get_at: str
    login_bonus_comeback_get_at: str
    login_bonus_comeback_get_day: int
    login_bonus_comeback_limit_at: str
    login_bonus_comeback_pattern: str
    login_bonus_count: int
    login_bonus_get_at: str
    login_bonus_pattern: str
    login_bonus_pattern_set_at: str
    login_bonus_start_dash_get_at: str
    login_bonus_start_dash_get_day: int
    login_bonus_start_dash_pattern: str
    login_bonus_total_get_at: str
    login_bonus_total_get_day: int
    login_day_count: int
    max_sortie_count: int
    my_page_card: dict[str, Any]
    my_page_card_id: int
    name: str
    password_notice: bool
    player_id: str
    rank: int
    received_guild_greeting_reward_at: str
    second_last_login_date: str
    sex: str
    sortie_count: int
    sortie_started_at: str
    subscription_free_trial_count: int
    total_exp_for_current_level: int
    total_exp_for_next_level: int
    use_money_daily_ap_cure_count: int
    used_player_skill_at: str
    user_id: str
    user_review_status: str


class UserStatus(BaseModel):
    """One row of `userStatusList`."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    check_period: int
    checked_at: str | None = None
    created_at: str
    periodic_point: int
    point: int
    status_id: str


class UserItem(BaseModel):
    """One row of `userItemList`."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    created_at: str
    environment_id: str
    item_id: str
    quantity: int
    total: int


class UserDeck(BaseModel):
    """One row of `userDeckList`."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    created_at: str
    deck_type: str
    user_card_id1: str | None = None
    user_card_id10: str | None = None
    user_card_id2: str | None = None
    user_card_id3: str | None = None
    user_card_id4: str | None = None
    user_card_id5: str | None = None
    user_card_id6: str | None = None
    user_card_id7: str | None = None
    user_card_id8: str | None = None
    user_card_id9: str | None = None
    user_knightmare_frame_id1: str | None = None
    user_knightmare_frame_id10: str | None = None
    user_knightmare_frame_id2: str | None = None
    user_knightmare_frame_id3: str | None = None
    user_knightmare_frame_id4: str | None = None
    user_knightmare_frame_id5: str | None = None
    user_knightmare_frame_id6: str | None = None
    user_knightmare_frame_id7: str | None = None
    user_knightmare_frame_id8: str | None = None
    user_knightmare_frame_id9: str | None = None


class UserCard(BaseModel):
    """One row of `userCardList`."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    avoid_rate: int
    block_num: int
    bonds_level: int
    bonds_point: int
    bonus_list: list[dict[str, Any]]
    card_id: int
    card_skill_level1: int
    card_skill_level2: int
    card_skill_locked1: bool
    card_skill_locked2: bool
    cost: int
    costume_id: int | None = None
    created_at: str
    defense_adjust: int
    expedition_dead_flg: bool
    expedition_hp: int | None = None
    expedition_hp_of_default: int | None = None
    expedition_hp_of_passive_rise: int | None = None
    experience: int
    far_attack_adjust: int
    far_attack_interval: int
    far_hit_accuracy: int
    favorite: bool
    hp: int
    is_archive_new: bool
    is_new: bool
    lb_count: int
    level: int
    near_attack_adjust: int
    near_attack_interval: int
    near_hit_accuracy: int
    relocation_time: int
    revision: int
    revision_class: int
    strength: int
    unlocked_feature_id_list: list[Any]
    user_card_id: str


class UserQuest(BaseModel):
    """One row of `userQuestList`."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    best_quest_rank: str
    cleared_at: str | None = None
    cleared_mission1: bool | None = None
    cleared_mission2: bool | None = None
    cleared_mission3: bool | None = None
    created_at: str
    is_new: bool | None = None
    quest: dict[str, Any]
    quest_id: int
    quest_status: str
    reward_a_received_at: str | None = None
    reward_b_received_at: str | None = None
    reward_mission_complete_received_at: str | None = None
    reward_s_received_at: str | None = None


MODELS: dict[str, tuple[type[BaseModel], bool]] = {
    "user": (User, False),
    "gameUser": (GameUser, False),
    "userStatusList": (UserStatus, True),
    "userItemList": (UserItem, True),
    "userDeckList": (UserDeck, True),
    "userCardList": (UserCard, True),
    "userQuestList": (UserQuest, True),
}
"""Model id to (row class, is a list of rows)."""
