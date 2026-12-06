import discord
from discord import app_commands
from discord.ext import commands


def pode_administrar(membro: discord.Member, id_do_cargo_admin: int | None) -> bool:
    if membro.guild_permissions.manage_guild:
        return True
    if id_do_cargo_admin is None:
        return False
    return any(cargo.id == id_do_cargo_admin for cargo in membro.roles)


class GrupoDeAdmin(app_commands.Group):
    def __init__(self, bot: commands.Bot, nome: str, descricao: str) -> None:
        super().__init__(name=nome, description=descricao, guild_only=True)
        self.bot = bot

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if pode_administrar(interaction.user, self.bot.config.admin_role_id):
            return True
        await interaction.response.send_message(
            "Só administradores podem usar este comando.", ephemeral=True
        )
        return False
