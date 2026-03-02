from django.core.management.base import BaseCommand

from game.models import Character, Ability, Spell, MapEffect
from battle.models import Match, Loadout


class Command(BaseCommand):
    help = "Seed completo: 6 personagens (4 habilidades), 25 feitiços, 10 efeitos de mapa."

    def add_arguments(self, parser):
        parser.add_argument(
            "--reset",
            action="store_true",
            help="Apaga partidas e todo o catálogo antes de popular novamente.",
        )

    def handle(self, *args, **options):

        if options["reset"]:
            # apaga partidas primeiro (Loadout protege Character)
            Loadout.objects.all().delete()
            Match.objects.all().delete()

            Ability.objects.all().delete()
            Spell.objects.all().delete()
            MapEffect.objects.all().delete()
            Character.objects.all().delete()

            self.stdout.write(self.style.WARNING("Reset completo aplicado (partidas + catálogo)."))

        # -----------------------
        # CHARACTERS + ABILITIES
        # -----------------------
        characters = [
            ("Guerreiro", 120, 10, 8, 8),
            ("Mago", 85, 13, 3, 12),
            ("Assassino", 95, 12, 4, 10),
            ("Paladino", 110, 9, 9, 9),
            ("Caçador", 100, 11, 5, 10),
            ("Necromante", 90, 12, 4, 12),
        ]

        base_abilities = [
            (1, "strike", "Golpe", "Dano físico padrão.", 1),
            (2, "guard", "Guarda", "Ganha DEF por 2 turnos.", 2),
            (3, "focus", "Foco", "Recupera mana.", 2),
            (4, "pierce", "Perfuração", "Dano que ignora parte da DEF.", 3),
        ]

        for name, hp, atk, df, mana in characters:
            character, _ = Character.objects.get_or_create(
                name=name,
                defaults={
                    "base_hp": hp,
                    "base_atk": atk,
                    "base_def": df,
                    "base_mana": mana,
                },
            )

            for slot, code, aname, desc, cd in base_abilities:
                Ability.objects.get_or_create(
                    character=character,
                    slot=slot,
                    defaults={
                        "code": code,
                        "name": aname,
                        "description": desc,
                        "cooldown": cd,
                    },
                )

        # -------------
        # SPELLS (25)
        # -------------
        spells = [
            ("survival_instinct", "Instinto de Sobrevivência", "Se HP <= 30, +3 DEF por 2 turnos.", 3, 2, "hp_le_30"),
            ("blood_pact", "Pacto de Sangue", "+2 ATK, -5 HP.", 2, 0, "none"),
            ("regen_rune", "Runa de Regeneração", "Regen 3 por 3 turnos.", 3, 3, "none"),
            ("nullify", "Anulação", "-2 ATK do inimigo.", 2, 0, "none"),
            ("weaken", "Enfraquecer", "-2 DEF do inimigo.", 2, 0, "none"),
            ("lifedrain", "Drenar Vida", "Causa 6 e cura 6.", 4, 0, "none"),

            ("ignite", "Incendiar", "Aplica DOT (placeholder).", 3, 2, "none"),
            ("freeze", "Congelar", "Reduz ATK (placeholder).", 3, 1, "none"),
            ("cleanse", "Purificar", "Remove debuffs (placeholder).", 2, 0, "none"),
            ("mirror_pain", "Espelho de Dor", "Reflete dano (placeholder).", 4, 1, "none"),
            ("arcane_steal", "Roubo Arcano", "Rouba buff (placeholder).", 4, 0, "none"),
            ("shield", "Escudo", "+4 DEF por 1 turno (placeholder).", 2, 1, "none"),

            ("mana_surge", "Surto de Mana", "+4 mana (placeholder).", 2, 0, "none"),
            ("execute", "Execução", "Se alvo HP <= 30, dano alto (placeholder).", 5, 0, "target_hp_le_30"),
            ("smoke", "Cortina de Fumaça", "Evasão (placeholder).", 3, 2, "none"),
            ("thorns", "Espinhos", "Retaliação (placeholder).", 3, 2, "none"),
            ("silence", "Silêncio", "Bloqueia feitiços 1 turno (placeholder).", 4, 1, "none"),
            ("vampiric_aura", "Aura Vampírica", "Lifesteal (placeholder).", 4, 2, "none"),
            ("stone_skin", "Pele de Pedra", "+DEF (placeholder).", 4, 3, "none"),
            ("quickness", "Rapidez", "Reduz cooldown (placeholder).", 3, 0, "none"),
            ("curse", "Maldição", "Debuff (placeholder).", 3, 2, "none"),
            ("blessing", "Bênção", "Buff (placeholder).", 3, 2, "none"),
            ("swap_stats", "Troca de Fôlego", "Troca ATK/DEF (placeholder).", 4, 1, "none"),
            ("time_lock", "Trava Temporal", "Inimigo perde turno (placeholder).", 6, 0, "none"),
            ("last_stand", "Último Suspiro", "Se HP baixo, buff (placeholder).", 5, 2, "hp_le_30"),
        ]

        for code, name, desc, cost, dur, cond in spells:
            Spell.objects.get_or_create(
                code=code,
                defaults={
                    "name": name,
                    "description": desc,
                    "mana_cost": cost,
                    "duration": dur,
                    "condition": cond,
                },
            )

        # -----------------
        # MAP EFFECTS (10)
        # -----------------
        maps = [
            ("lifesteal_10", "Sangue no Ar", "Ataques curam 10% do dano.", 10),
            ("regen_field", "Campo de Regeneração", "+2 HP para ambos por turno.", 8),
            ("arcane_tax", "Imposto Arcano", "-1 mana por turno.", 7),
            ("fragile_armor", "Armadura Frágil", "-1 DEF por turno.", 6),

            ("storm", "Tempestade", "Efeitos caóticos (placeholder).", 5),
            ("dark_mist", "Névoa Sombria", "Debuffs aleatórios (placeholder).", 4),
            ("holy_ground", "Solo Sagrado", "Curas aumentadas (placeholder).", 4),
            ("mana_rich", "Fonte de Mana", "Mana extra (placeholder).", 5),
            ("lava", "Chão de Lava", "Dano por turno (placeholder).", 3),
            ("mirror_zone", "Zona de Espelhos", "Reflexos (placeholder).", 2),
        ]

        for code, name, desc, weight in maps:
            MapEffect.objects.get_or_create(
                code=code,
                defaults={
                    "name": name,
                    "description": desc,
                    "weight": weight,
                },
            )

        self.stdout.write(self.style.SUCCESS("Seed FULL concluído com sucesso!"))