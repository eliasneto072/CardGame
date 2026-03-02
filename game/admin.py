from django.contrib import admin
from .models import Character, Ability, Spell, MapEffect

admin.site.register(Character)
admin.site.register(Ability)
admin.site.register(Spell)
admin.site.register(MapEffect)