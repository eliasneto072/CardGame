from django.db import models


class Character(models.Model):
    name = models.CharField(max_length=80)
    base_hp = models.IntegerField(default=100)
    base_atk = models.IntegerField(default=10)
    base_def = models.IntegerField(default=5)
    base_mana = models.IntegerField(default=10)

    image = models.ImageField(upload_to='character', null=True, blank=True)

    def __str__(self):
        return self.name


class Ability(models.Model):
    character = models.ForeignKey(
        Character, on_delete=models.CASCADE, related_name="abilities"
    )
    slot = models.PositiveSmallIntegerField()  # 1..4
    code = models.SlugField()
    name = models.CharField(max_length=80)
    description = models.TextField()
    cooldown = models.PositiveSmallIntegerField(default=1)

    # ✅ NOVO
    tags = models.JSONField(default=list, blank=True)

    image = models.ImageField(upload_to='ability', null=True, blank=True)

    class Meta:
        unique_together = [("character", "slot"), ("character", "code")]

    def __str__(self):
        return f"{self.character.name} - {self.name} - {self.code}"


class Spell(models.Model):
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=80)
    description = models.TextField()

    mana_cost = models.PositiveSmallIntegerField(default=2)
    duration = models.PositiveSmallIntegerField(default=0)
    condition = models.CharField(max_length=30, default="none")

    image = models.ImageField(upload_to="spell", null=True, blank=True)

    def __str__(self):
        return f'{self.name} -- {self.code}'


class MapEffect(models.Model):
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=80)
    description = models.TextField()
    weight = models.PositiveSmallIntegerField(default=10)

    def __str__(self):
        return self.name