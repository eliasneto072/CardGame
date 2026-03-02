from django.db import models
from django.contrib.auth.models import User
from game.models import Character, Spell

class Match(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    status = models.CharField(max_length=20, default="running")  # running|ended
    turn = models.IntegerField(default=1)

    # estado completo do combate (player/bot/map/log)
    state = models.JSONField(default=dict)

    created_at = models.DateTimeField(auto_now_add=True)

class Loadout(models.Model):
    match = models.OneToOneField(Match, on_delete=models.CASCADE)
    character = models.ForeignKey(Character, on_delete=models.PROTECT)
    spells = models.ManyToManyField(Spell)  # aqui você limita para 10 na validação

