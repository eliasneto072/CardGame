from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from game.models import Character, Spell, Ability, MapEffect
from .models import Match, Loadout
from .engine import (
    new_state, use_ability, cast_spell, bot_action, end_turn, check_end, add_log
)


def home(request):
    matches = []
    if request.user.is_authenticated:
        matches = Match.objects.filter(user=request.user).order_by("-id")[:10]
    return render(request, "home.html", {"matches": matches})


@login_required
def new_match(request):
    characters = Character.objects.all().order_by("name")
    spells = Spell.objects.all().order_by("name")

    if request.method == "POST":
        char_id = request.POST.get("character")
        spell_ids = request.POST.getlist("spells")

        if not char_id:
            return render(request, "new_match.html", {
                "characters": characters,
                "spells": spells,
                "error": "Escolha um personagem.",
            })

        if len(spell_ids) != 10:
            return render(request, "new_match.html", {
                "characters": characters,
                "spells": spells,
                "error": "Escolha exatamente 10 feitiços para sua build.",
            })

        character = get_object_or_404(Character, id=char_id)

        abilities = list(Ability.objects.filter(character=character).order_by("slot"))
        if len(abilities) != 4:
            return render(request, "new_match.html", {
                "characters": characters,
                "spells": spells,
                "error": "Esse personagem precisa ter exatamente 4 habilidades cadastradas.",
            })

        map_effects = list(MapEffect.objects.all())
        if not map_effects:
            return render(request, "new_match.html", {
                "characters": characters,
                "spells": spells,
                "error": "Cadastre MapEffect antes de iniciar partidas.",
            })

        match = Match.objects.create(user=request.user, status="running", turn=1)
        loadout = Loadout.objects.create(match=match, character=character)
        loadout.spells.set(Spell.objects.filter(id__in=spell_ids))

        match.state = new_state(character, abilities, map_effects)
        match.turn = match.state["turn"]
        match.status = match.state["status"]
        match.save()

        messages.success(request, "Partida criada!")
        return redirect("match_view", match_id=match.id)

    return render(request, "new_match.html", {
        "characters": characters,
        "spells": spells,
    })


@login_required
def match_view(request, match_id):
    match = get_object_or_404(Match, id=match_id, user=request.user)
    loadout = get_object_or_404(Loadout, match=match)

    spells = loadout.spells.all().order_by("name")

    # ✅ abilities do banco (tem image)
    abilities_db = Ability.objects.filter(character=loadout.character).order_by("slot")

    return render(request, "match.html", {
        "match": match,
        "loadout": loadout,
        "spells": spells,
        "abilities_db": abilities_db,
    })


@login_required
def play_turn(request, match_id):
    if request.method != "POST":
        return redirect("match_view", match_id=match_id)

    match = get_object_or_404(Match, id=match_id, user=request.user)
    loadout = get_object_or_404(Loadout, match=match)

    if match.status != "running":
        return redirect("match_view", match_id=match.id)

    state = match.state
    map_effects = list(MapEffect.objects.all())

    action = request.POST.get("action")
    spell_code = request.POST.get("spell")
    ability_code = request.POST.get("ability")

    if state.get("status") != "running":
        return redirect("match_view", match_id=match.id)

    # 1) SPELL = ação livre
    if action == "spell":
        if not spell_code:
            add_log(state, "Nenhum feitiço selecionado.")
        else:
            if not loadout.spells.filter(code=spell_code).exists():
                add_log(state, "Feitiço inválido para sua build.")
            else:
                spell = loadout.spells.get(code=spell_code)
                cast_spell(state, spell)
                check_end(state)

        match.state = state
        match.status = state.get("status", match.status)
        match.turn = state.get("turn", match.turn)
        match.save()
        return redirect("match_view", match_id=match.id)

    # 2) ação principal = fecha turno
    if action == "attack":
        use_ability(state, "strike")

    elif action == "ability":
        if not ability_code:
            add_log(state, "Nenhuma habilidade selecionada.")
        else:
            use_ability(state, ability_code)

    else:
        add_log(state, "Ação inválida.")

    check_end(state)

    if state["status"] == "running":
        bot_action(state)
        check_end(state)

    if state["status"] == "running":
        end_turn(state, map_effects)

    match.state = state
    match.turn = state.get("turn", match.turn)
    match.status = state.get("status", match.status)
    match.save()

    return redirect("match_view", match_id=match.id)


@login_required
def abandon_match(request, match_id):
    match = get_object_or_404(Match, id=match_id, user=request.user)
    if match.status == "running":
        match.status = "ended"
        state = match.state
        state["status"] = "ended"
        add_log(state, "Partida abandonada.")
        match.state = state
        match.save()
        messages.info(request, "Partida encerrada.")
    return redirect("home")