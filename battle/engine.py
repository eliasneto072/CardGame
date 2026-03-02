import random

# -----------------------
# Utils
# -----------------------
def weighted_choice(items):
    total = sum(i["weight"] for i in items)
    r = random.randint(1, total)
    acc = 0
    for it in items:
        acc += it["weight"]
        if r <= acc:
            return it
    return items[-1]

def add_log(state, text):
    state["log"].append(f"T{state['turn']}: {text}")

def dmg(atk, defense, base):
    return max(1, base + atk - defense)

# -----------------------
# Buff helpers
# -----------------------
def add_buff(entity, code, turns_left, **data):
    for b in entity["buffs"]:
        if b["code"] == code:
            b["turns_left"] = max(b["turns_left"], turns_left)
            b.update(data)
            return b
    b = {"code": code, "turns_left": turns_left}
    b.update(data)
    entity["buffs"].append(b)
    return b

def has_buff(entity, code):
    return any(b["code"] == code for b in entity["buffs"])

def get_buff(entity, code):
    for b in entity["buffs"]:
        if b["code"] == code:
            return b
    return None

def remove_buff(entity, code):
    entity["buffs"] = [b for b in entity["buffs"] if b["code"] != code]

def pop_buff(entity, code):
    existed = has_buff(entity, code)
    remove_buff(entity, code)
    return existed

def tick_buffs(entity):
    new_buffs = []
    for b in entity["buffs"]:
        b["turns_left"] -= 1
        if b["turns_left"] > 0:
            new_buffs.append(b)
    entity["buffs"] = new_buffs

# -----------------------
# Stats recalculados
# -----------------------
def get_stat(entity, stat):
    base_key = f"base_{stat}"
    value = entity.get(base_key, entity.get(stat, 0))

    for b in entity["buffs"]:
        if b.get("kind") == "stat_mod" and b.get("stat") == stat:
            delta = int(b.get("delta", 0))
            stacks = int(b.get("stacks", 1))
            value += delta * stacks

    return max(0, value)

def add_stat_buff(entity, code, turns_left, stat, delta, stacks=1, max_stacks=None, refresh=True):
    b = get_buff(entity, code)
    if b:
        if refresh:
            b["turns_left"] = max(b["turns_left"], turns_left)

        cur = int(b.get("stacks", 1))
        cur += int(stacks)
        if max_stacks is not None:
            cur = min(cur, int(max_stacks))

        b["stacks"] = cur
        b["stat"] = stat
        b["delta"] = delta
        b["kind"] = "stat_mod"
        if max_stacks is not None:
            b["max_stacks"] = int(max_stacks)
        return b

    data = {
        "kind": "stat_mod",
        "stat": stat,
        "delta": delta,
        "stacks": int(stacks),
    }
    if max_stacks is not None:
        data["max_stacks"] = int(max_stacks)
    return add_buff(entity, code, turns_left, **data)

# -----------------------
# Clamp + HUD
# -----------------------
def clamp_resources(entity):
    max_hp = entity.get("base_hp", entity.get("hp", 0))
    max_mana = entity.get("base_mana", entity.get("mana", 0))

    entity["hp"] = max(0, min(int(entity.get("hp", 0)), int(max_hp)))
    entity["mana"] = max(0, min(int(entity.get("mana", 0)), int(max_mana)))

def sync_display_stats(state):
    state["player"]["atk"] = get_stat(state["player"], "atk")
    state["player"]["def"] = get_stat(state["player"], "def")
    state["bot"]["atk"] = get_stat(state["bot"], "atk")
    state["bot"]["def"] = get_stat(state["bot"], "def")

# -----------------------
# Ability helpers (TAGS)
# -----------------------
def get_ability_data(state, ability_code):
    for a in state.get("abilities", []):
        if a["code"] == ability_code:
            return a
    return None

def get_ability_tags(state, ability_code):
    a = get_ability_data(state, ability_code)
    return a.get("tags", []) if a else []

def apply_general_tag_combos(state, ability_code, attacker, target, base_damage, is_stolen=False):
    tags = get_ability_tags(state, ability_code)
    bonus = 0
    heal_bonus = 0

    # combo geral: enfraquecer + qualquer habilidade perfurante
    if "pierce" in tags and pop_buff(target, "weakened"):
        bonus += 5
        add_log(state, "COMBO! Enfraquecer + habilidade perfurante: +5 dano")

    # combo geral: anulação + qualquer habilidade strike/impacto
    if "strike" in tags and pop_buff(target, "nullified"):
        bonus += 4
        add_log(state, "COMBO! Anulação + habilidade de impacto: +4 dano")

    # combo geral: mark + qualquer habilidade drain
    if "drain" in tags and pop_buff(target, "marked"):
        bonus += 4
        heal_bonus += 4
        add_log(state, "COMBO! Marca + habilidade de dreno: +4 dano e +4 cura")

    # combo geral: empower + habilidade roubada ofensiva
    if is_stolen and ("strike" in tags or "pierce" in tags):
        if pop_buff(attacker, "empower"):
            bonus += 3
            add_log(state, "COMBO! Empower + habilidade roubada ofensiva: +3 dano")

    # combo necromântico geral
    if "necrotic" in tags and pop_buff(target, "soul_mark"):
        bonus += 3
        add_log(state, "COMBO! Marca da Alma + habilidade necromântica: +3 dano")

    return base_damage + bonus, heal_bonus

# -----------------------
# State
# -----------------------
def new_state(character, abilities, map_effects):
    eff = weighted_choice([{"code": m.code, "weight": m.weight} for m in map_effects])["code"]
    bot_pool = ["strike", "guard", "focus", "pierce"]

    state = {
        "turn": 1,
        "map": {"effect": eff, "turns_to_change": 2},
        "player": {
            "hp": character.base_hp,
            "mana": character.base_mana,
            "base_hp": character.base_hp,
            "base_mana": character.base_mana,
            "base_atk": character.base_atk,
            "base_def": character.base_def,
            "buffs": [],
            "cooldowns": {},
            "stolen_ability": None,
        },
        "bot": {
            "hp": 100,
            "mana": 10,
            "base_hp": 100,
            "base_mana": 10,
            "base_atk": 9,
            "base_def": 4,
            "buffs": [],
            "cooldowns": {},
            "ability_pool": bot_pool,
        },
        "abilities": [
            {
                "slot": a.slot,
                "code": a.code,
                "name": a.name,
                "cooldown": a.cooldown,
                "tags": a.tags or [],
            }
            for a in abilities
        ],
        "log": ["Partida iniciada!"],
        "status": "running",
    }

    clamp_resources(state["player"])
    clamp_resources(state["bot"])
    sync_display_stats(state)
    return state

# -----------------------
# Turn system
# -----------------------
def tick_timers(entity):
    cd = entity["cooldowns"]
    for k in list(cd.keys()):
        cd[k] -= 1
        if cd[k] <= 0:
            del cd[k]

    tick_buffs(entity)

    if entity.get("stolen_ability"):
        entity["stolen_ability"]["turns_left"] -= 1
        if entity["stolen_ability"]["turns_left"] <= 0:
            entity["stolen_ability"] = None

def apply_buffs_passive(state):
    for b in state["player"]["buffs"]:
        if b["code"] == "regen":
            state["player"]["hp"] += int(b.get("amount", 2))
    for b in state["bot"]["buffs"]:
        if b["code"] == "regen":
            state["bot"]["hp"] += int(b.get("amount", 2))

def apply_map_effect(state):
    eff = state["map"]["effect"]

    if eff == "lifesteal_10":
        return

    if eff == "regen_field":
        state["player"]["hp"] += 2
        state["bot"]["hp"] += 2
        add_log(state, "Mapa: Campo de Regeneração (+2 HP para ambos)")
        return

    if eff == "arcane_tax":
        state["player"]["mana"] = max(0, state["player"]["mana"] - 1)
        state["bot"]["mana"] = max(0, state["bot"]["mana"] - 1)
        add_log(state, "Mapa: Imposto Arcano (-1 mana para ambos)")
        return

    if eff == "fragile_armor":
        add_stat_buff(state["player"], "map_fragile_armor", 1, "def", -1, stacks=1, max_stacks=1, refresh=True)
        add_stat_buff(state["bot"], "map_fragile_armor", 1, "def", -1, stacks=1, max_stacks=1, refresh=True)
        add_log(state, "Mapa: Armadura Frágil (-1 DEF para ambos)")
        return

def maybe_change_map(state, map_effects):
    state["map"]["turns_to_change"] -= 1
    if state["map"]["turns_to_change"] <= 0:
        eff = weighted_choice([{"code": m.code, "weight": m.weight} for m in map_effects])["code"]
        state["map"]["effect"] = eff
        state["map"]["turns_to_change"] = 2
        add_log(state, f"Mapa mudou para: {eff}")

def lifesteal_if_any(state, attacker, amount):
    if state["map"]["effect"] == "lifesteal_10":
        heal = max(1, amount // 10)
        attacker["hp"] += heal
        add_log(state, f"Mapa: Lifesteal curou {heal}")

# -----------------------
# Conditions
# -----------------------
def check_spell_condition(state, spell, caster_side):
    caster = state[caster_side]
    target = state["bot" if caster_side == "player" else "player"]

    if spell.condition == "none":
        return True
    if spell.condition == "hp_le_30":
        return caster["hp"] <= 30
    if spell.condition == "target_hp_le_30":
        return target["hp"] <= 30
    return False

# -----------------------
# Abilities
# -----------------------
def use_ability(state, ability_code):
    p = state["player"]

    stolen = p.get("stolen_ability")
    if stolen and ability_code == stolen["code"]:
        add_log(state, f"Você usou a habilidade roubada: {ability_code}!")
        _run_ability_logic(state, ability_code, is_stolen=True)
        clamp_resources(state["player"])
        clamp_resources(state["bot"])
        sync_display_stats(state)
        return

    if ability_code in p["cooldowns"]:
        add_log(state, "Habilidade em cooldown.")
        sync_display_stats(state)
        return

    _run_ability_logic(state, ability_code, is_stolen=False)
    clamp_resources(state["player"])
    clamp_resources(state["bot"])
    sync_display_stats(state)

def _run_ability_logic(state, ability_code, is_stolen=False):
    p = state["player"]
    bot = state["bot"]

    patk = get_stat(p, "atk")
    bdef = get_stat(bot, "def")
    tags = get_ability_tags(state, ability_code)

    # -------------------
    # STRIKE base
    # -------------------
    if ability_code == "strike":
        base = 8
        base, heal_bonus = apply_general_tag_combos(
            state, ability_code, p, bot, base_damage=base, is_stolen=is_stolen
        )

        damage = dmg(patk, bdef, base=base)
        bot["hp"] -= damage
        if heal_bonus:
            p["hp"] += heal_bonus

        add_log(state, f"Você usou Golpe e causou {damage}")
        lifesteal_if_any(state, p, damage)

        if not is_stolen:
            p["cooldowns"][ability_code] = 1

    # -------------------
    # GUARD
    # -------------------
    elif ability_code == "guard":
        add_stat_buff(p, "shield", 2, "def", +3, stacks=1, max_stacks=1, refresh=True)
        add_log(state, "Você usou Guarda (+3 DEF por 2 turnos)")
        if not is_stolen:
            p["cooldowns"][ability_code] = 2

    # -------------------
    # FOCUS
    # -------------------
    elif ability_code == "focus":
        p["mana"] += 3
        add_log(state, "Você usou Foco (+3 mana)")
        if not is_stolen:
            p["cooldowns"][ability_code] = 2

    # -------------------
    # PIERCE base
    # -------------------
    elif ability_code == "pierce":
        base = 7
        base, heal_bonus = apply_general_tag_combos(
            state, ability_code, p, bot, base_damage=base, is_stolen=is_stolen
        )

        effective_def = max(0, get_stat(bot, "def") - 3)
        damage = max(1, base + patk - effective_def)
        bot["hp"] -= damage
        if heal_bonus:
            p["hp"] += heal_bonus

        add_log(state, f"Você usou Perfuração e causou {damage}")
        lifesteal_if_any(state, p, damage)

        if not is_stolen:
            p["cooldowns"][ability_code] = 3

    # -------------------
    # NECROMANTE - Toque Sepulcral
    # tags esperadas: strike, drain, necrotic, melee
    # -------------------
    elif ability_code == "grave_touch":
        base = 6
        base, heal_bonus = apply_general_tag_combos(
            state, ability_code, p, bot, base_damage=base, is_stolen=is_stolen
        )

        damage = dmg(patk, bdef, base=base)
        bot["hp"] -= damage

        self_heal = max(2, damage // 2) + heal_bonus
        p["hp"] += self_heal

        add_log(state, f"Você usou Toque Sepulcral, causou {damage} e curou {self_heal}")
        lifesteal_if_any(state, p, damage)

        if not is_stolen:
            p["cooldowns"][ability_code] = 2

    # -------------------
    # NECROMANTE - Lança de Osso
    # tags esperadas: pierce, necrotic, ranged
    # -------------------
    elif ability_code == "bone_spear":
        base = 9
        base, heal_bonus = apply_general_tag_combos(
            state, ability_code, p, bot, base_damage=base, is_stolen=is_stolen
        )

        effective_def = max(0, get_stat(bot, "def") - 4)
        damage = max(1, base + patk - effective_def)
        bot["hp"] -= damage

        if heal_bonus:
            p["hp"] += heal_bonus

        add_log(state, f"Você usou Lança de Osso e causou {damage}")
        lifesteal_if_any(state, p, damage)

        if not is_stolen:
            p["cooldowns"][ability_code] = 3

    # -------------------
    # NECROMANTE - Colheita de Almas
    # tags esperadas: utility, necrotic, finisher
    # -------------------
    elif ability_code == "soul_harvest":
        mana_gain = 2

        if bot["hp"] <= 30:
            mana_gain += 2
            add_log(state, "COMBO! Colheita de Almas em alvo enfraquecido: +2 mana extra")

        if pop_buff(bot, "marked"):
            mana_gain += 2
            add_log(state, "COMBO! Marca consumida por Colheita de Almas: +2 mana extra")

        if pop_buff(bot, "soul_mark"):
            mana_gain += 1
            add_log(state, "COMBO! Marca da Alma consumida: +1 mana extra")

        p["mana"] += mana_gain
        add_log(state, f"Você usou Colheita de Almas e recuperou {mana_gain} mana")

        if not is_stolen:
            p["cooldowns"][ability_code] = 3

    # -------------------
    # NECROMANTE - Muralha dos Mortos
    # tags esperadas: shield, necrotic, utility
    # -------------------
    elif ability_code == "wall_of_bones":
        add_stat_buff(p, "wall_of_bones", 2, "def", +4, stacks=1, max_stacks=1, refresh=True)

        if has_buff(p, "regen"):
            add_stat_buff(p, "wall_regen_combo", 2, "def", +2, stacks=1, max_stacks=1, refresh=True)
            add_log(state, "COMBO! Regeneração + Muralha dos Mortos: +2 DEF extra")

        add_log(state, "Você usou Muralha dos Mortos (+4 DEF por 2 turnos)")

        if not is_stolen:
            p["cooldowns"][ability_code] = 3

    else:
        add_log(state, f"Habilidade não implementada: {ability_code}")

# -----------------------
# Spells
# -----------------------
def cast_spell(state, spell):
    caster = state["player"]
    target = state["bot"]
    code = spell.code

    if code == "empower" and not caster.get("stolen_ability"):
        add_log(state, "Feitiço: Empower falhou — você não tem habilidade roubada ativa.")
        sync_display_stats(state)
        return

    if caster["mana"] < spell.mana_cost:
        add_log(state, "Sem mana para esse feitiço.")
        sync_display_stats(state)
        return

    if not check_spell_condition(state, spell, "player"):
        add_log(state, "Condição do feitiço não atendida.")
        sync_display_stats(state)
        return

    caster["mana"] -= spell.mana_cost

    if code == "survival_instinct":
        add_stat_buff(caster, "shield", 2, "def", +3, stacks=1, max_stacks=1, refresh=True)

        if has_buff(caster, "regen"):
            add_stat_buff(caster, "survival_combo_def", 2, "def", +2, stacks=1, max_stacks=1, refresh=True)
            caster["hp"] += 3
            add_log(state, "COMBO! Runa de Regeneração + Instinto: +2 DEF extra e curou 3")

        add_log(state, "Feitiço: Instinto de Sobrevivência (+3 DEF por 2 turnos)")

    elif code == "blood_pact":
        caster["hp"] -= 5
        b = add_stat_buff(caster, "blood_pact", 3, "atk", +2, stacks=1, max_stacks=3, refresh=True)
        add_log(state, f"Feitiço: Pacto de Sangue (+2 ATK por stack, -5 HP) — stacks: {b.get('stacks',1)}/3")

    elif code == "regen_rune":
        add_buff(caster, "regen", 3, amount=3)
        add_log(state, "Feitiço: Runa de Regeneração (regen 3 por 3 turnos)")

    elif code == "nullify":
        add_buff(target, "nullified", 2)
        add_log(state, "Feitiço: Anulação (habilidade strike causa dano extra)")

    elif code == "weaken":
        add_buff(target, "weakened", 3)
        add_log(state, "Feitiço: Enfraquecer (habilidade perfurante causa dano extra)")

    elif code == "mark":
        add_buff(target, "marked", 2)
        add_log(state, "Feitiço: Marca de Sangue (habilidade drain fica mais forte)")

    elif code == "soul_mark":
        add_buff(target, "soul_mark", 3)
        add_log(state, "Feitiço: Marca da Alma (habilidade necrotic causa dano extra)")

    elif code == "lifedrain":
        # continua funcionando como spell própria
        damage = 6
        if pop_buff(target, "marked"):
            damage += 4
            add_log(state, "COMBO! Marca + Drenar Vida: drenou mais forte!")

        target["hp"] -= damage
        caster["hp"] += damage
        add_log(state, f"Feitiço: Drenar Vida (causou {damage} e curou {damage})")

    elif code == "arcane_burst":
        mana_now = caster["mana"]
        damage = 4 + (mana_now // 2)

        extra_cost = 2 if caster["mana"] >= 2 else 0
        if extra_cost:
            caster["mana"] -= extra_cost
            add_log(state, f"Arcane Burst consumiu {extra_cost} mana extra.")

        target["hp"] -= damage
        add_log(state, f"Feitiço: Explosão Arcana (causou {damage})")

    elif code == "steal_skill":
        pool = state["bot"].get("ability_pool") or ["strike", "guard", "focus", "pierce"]
        stolen = random.choice(pool)
        caster["stolen_ability"] = {"code": stolen, "turns_left": 2}
        add_log(state, f"Feitiço: Roubo de Habilidade — você roubou '{stolen}' por 2 turnos!")

    elif code == "empower":
        add_buff(caster, "empower", 2)
        add_log(state, "Feitiço: Empower (próxima habilidade roubada ofensiva ganha +3 dano)")

    else:
        add_log(state, f"Feitiço não implementado: {code}")

    clamp_resources(state["player"])
    clamp_resources(state["bot"])
    sync_display_stats(state)

# -----------------------
# Bot helpers
# -----------------------
def bot_basic_attack(state):
    b = state["bot"]
    p = state["player"]

    batk = get_stat(b, "atk")
    pdef = get_stat(p, "def")

    damage = dmg(batk, pdef, base=6)
    p["hp"] -= damage
    add_log(state, f"Bot atacou e causou {damage}")

def bot_heavy_attack(state):
    b = state["bot"]
    p = state["player"]

    batk = get_stat(b, "atk")
    pdef = get_stat(p, "def")

    damage = dmg(batk, pdef, base=9)
    p["hp"] -= damage
    add_log(state, f"Bot usou ataque pesado e causou {damage}")

def bot_guard(state):
    b = state["bot"]
    add_stat_buff(b, "bot_guard", 2, "def", +2, stacks=1, max_stacks=1, refresh=True)
    add_log(state, "Bot entrou em guarda (+2 DEF por 2 turnos)")

def bot_focus(state):
    b = state["bot"]
    b["mana"] += 3
    add_log(state, "Bot usou Foco (+3 mana)")

def bot_regen(state):
    b = state["bot"]
    b["mana"] -= 2
    add_buff(b, "regen", 3, amount=2)
    add_log(state, "Bot conjurou Regen (2 por 3 turnos)")

# -----------------------
# Bot AI
# -----------------------
def bot_action(state):
    b = state["bot"]
    p = state["player"]

    if b["hp"] <= 30 and b["mana"] >= 2 and not has_buff(b, "regen"):
        bot_regen(state)
        if p["hp"] <= 25:
            bot_heavy_attack(state)
        else:
            bot_basic_attack(state)

        clamp_resources(state["bot"])
        clamp_resources(state["player"])
        sync_display_stats(state)
        return

    if p["hp"] <= 20:
        if random.random() < 0.65:
            bot_heavy_attack(state)
        else:
            bot_basic_attack(state)

        clamp_resources(state["bot"])
        clamp_resources(state["player"])
        sync_display_stats(state)
        return

    if b["mana"] <= 2 and random.random() < 0.45:
        bot_focus(state)
        bot_basic_attack(state)

        clamp_resources(state["bot"])
        clamp_resources(state["player"])
        sync_display_stats(state)
        return

    if not has_buff(b, "bot_guard") and random.random() < 0.20:
        bot_guard(state)
        bot_basic_attack(state)

        clamp_resources(state["bot"])
        clamp_resources(state["player"])
        sync_display_stats(state)
        return

    roll = random.random()
    if roll < 0.20:
        bot_heavy_attack(state)
    else:
        bot_basic_attack(state)

    clamp_resources(state["bot"])
    clamp_resources(state["player"])
    sync_display_stats(state)

def check_end(state):
    if state["player"]["hp"] <= 0:
        state["status"] = "ended"
        add_log(state, "Você perdeu!")
    elif state["bot"]["hp"] <= 0:
        state["status"] = "ended"
        add_log(state, "Você venceu!")

def end_turn(state, map_effects):
    tick_timers(state["player"])
    tick_timers(state["bot"])

    apply_buffs_passive(state)
    apply_map_effect(state)

    maybe_change_map(state, map_effects)

    clamp_resources(state["player"])
    clamp_resources(state["bot"])
    sync_display_stats(state)

    state["turn"] += 1