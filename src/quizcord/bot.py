import logging

import discord
from discord import app_commands
from discord.ext import commands

from quizcord.config import Config
from quizcord.db import abrir_conexao

log = logging.getLogger("quizcord")


class QuizBot(commands.Bot):
    def __init__(self, config: Config) -> None:
        super().__init__(command_prefix=commands.when_mentioned, intents=discord.Intents.default())
        self.config = config
        self.conexao = abrir_conexao(config.database_path)

    async def setup_hook(self) -> None:
        self.tree.on_error = self._avisar_erro_do_comando
        self.tree.add_command(ping)
        await self.load_extension("quizcord.cogs.jogador")
        await self.load_extension("quizcord.cogs.admin")
        await self.load_extension("quizcord.cogs.placar")
        await self._sincronizar_comandos()

    async def _avisar_erro_do_comando(
        self, interaction: discord.Interaction, erro: app_commands.AppCommandError
    ) -> None:
        nome_do_comando = interaction.command.qualified_name if interaction.command else "?"
        log.error("Erro no comando /%s", nome_do_comando, exc_info=erro)

        aviso = "Deu erro neste comando. Avise quem cuida do bot."
        if interaction.response.is_done():
            await interaction.followup.send(aviso, ephemeral=True)
            return
        await interaction.response.send_message(aviso, ephemeral=True)

    async def _sincronizar_comandos(self) -> None:
        if self.config.dev_guild_id is None:
            await self.tree.sync()
            return
        servidor = discord.Object(id=self.config.dev_guild_id)
        self.tree.copy_global_to(guild=servidor)
        await self.tree.sync(guild=servidor)

    async def close(self) -> None:
        await super().close()
        self.conexao.close()

    async def on_ready(self) -> None:
        log.info("Conectado como %s", self.user)


@app_commands.command(name="ping", description="Mostra se o bot está vivo")
async def ping(interaction: discord.Interaction) -> None:
    latencia_ms = round(interaction.client.latency * 1000)
    await interaction.response.send_message(f"Pong! {latencia_ms} ms", ephemeral=True)
