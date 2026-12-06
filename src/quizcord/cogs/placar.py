from collections.abc import Callable

import discord
from discord import app_commands
from discord.ext import commands

from quizcord import placar
from quizcord.cogs.permissoes import GrupoDeAdmin

SEGUNDOS_PARA_CONFIRMAR = 60
TAMANHO_MAXIMO_DO_MOTIVO = 200
LIBERAR_PERGUNTAS = "liberar"
MANTER_PERGUNTAS = "manter"


class Confirmacao(discord.ui.View):
    def __init__(
        self,
        interacao_original: discord.Interaction,
        executar_acao: Callable[[], str],
    ) -> None:
        super().__init__(timeout=SEGUNDOS_PARA_CONFIRMAR)
        self.interacao_original = interacao_original
        self.admin_id = interacao_original.user.id
        self.executar_acao = executar_acao

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id == self.admin_id:
            return True
        await interaction.response.send_message("Só quem pediu pode confirmar.", ephemeral=True)
        return False

    @discord.ui.button(label="Sim, confirmar", style=discord.ButtonStyle.danger)
    async def confirmar(self, interaction: discord.Interaction, botao: discord.ui.Button) -> None:
        self.stop()
        texto = self.executar_acao()
        await interaction.response.edit_message(content=texto, view=None)

    @discord.ui.button(label="Cancelar", style=discord.ButtonStyle.secondary)
    async def cancelar(self, interaction: discord.Interaction, botao: discord.ui.Button) -> None:
        self.stop()
        await interaction.response.edit_message(content="Cancelado. Nada mudou.", view=None)

    async def on_timeout(self) -> None:
        texto = "O tempo acabou. Nada mudou."
        try:
            await self.interacao_original.edit_original_response(content=texto, view=None)
        except discord.HTTPException:
            return


class GrupoPlacar(GrupoDeAdmin):
    def __init__(self, bot: commands.Bot) -> None:
        super().__init__(bot, "placar", "Mexer nos pontos dos jogadores")

    async def _pedir_confirmacao(
        self,
        interaction: discord.Interaction,
        aviso: str,
        executar_acao: Callable[[], str],
    ) -> None:
        visao = Confirmacao(interaction, executar_acao)
        await interaction.response.send_message(
            f"⚠️ {aviso}\nTem certeza?", view=visao, ephemeral=True
        )

    @app_commands.command(name="ajustar", description="Dá ou tira pontos de um jogador")
    @app_commands.describe(
        usuario="Quem vai receber o ajuste",
        pontos="Quantos pontos. Use número negativo para tirar.",
        motivo="Por que (opcional)",
    )
    async def ajustar(
        self,
        interaction: discord.Interaction,
        usuario: discord.Member,
        pontos: int,
        motivo: app_commands.Range[str, 1, TAMANHO_MAXIMO_DO_MOTIVO] | None = None,
    ) -> None:
        guild_id = str(interaction.guild_id)
        texto_do_motivo = motivo or "ajuste manual"
        placar.ajustar_pontos(
            self.bot.conexao,
            guild_id,
            str(usuario.id),
            pontos,
            texto_do_motivo,
            str(interaction.user.id),
        )
        total = placar.somar_pontos(self.bot.conexao, guild_id, str(usuario.id))
        await interaction.response.send_message(
            f"{usuario.display_name}: {pontos:+d} ponto(s). Agora tem {total}.",
            ephemeral=True,
        )

    @app_commands.command(name="definir", description="Deixa um jogador com um total exato")
    @app_commands.describe(usuario="Quem vai mudar", pontos="O novo total")
    async def definir(
        self, interaction: discord.Interaction, usuario: discord.Member, pontos: int
    ) -> None:
        placar.definir_pontos(
            self.bot.conexao,
            str(interaction.guild_id),
            str(usuario.id),
            pontos,
            str(interaction.user.id),
        )
        await interaction.response.send_message(
            f"{usuario.display_name} agora tem {pontos} ponto(s).", ephemeral=True
        )

    @app_commands.command(
        name="definir-todos", description="Deixa todos os jogadores com o mesmo total"
    )
    @app_commands.describe(pontos="O novo total de todo mundo")
    async def definir_todos(self, interaction: discord.Interaction, pontos: int) -> None:
        guild_id = str(interaction.guild_id)
        admin_id = str(interaction.user.id)

        def executar() -> str:
            quantidade = placar.definir_pontos_de_todos(
                self.bot.conexao, guild_id, pontos, admin_id
            )
            return f"Pronto. {quantidade} jogador(es) agora têm {pontos} ponto(s)."

        aviso = f"Todos os jogadores vão ficar com {pontos} ponto(s)."
        await self._pedir_confirmacao(interaction, aviso, executar)

    @app_commands.command(name="zerar", description="Zera os pontos de todo mundo")
    @app_commands.describe(perguntas="As perguntas já respondidas voltam para o jogo?")
    @app_commands.choices(
        perguntas=[
            app_commands.Choice(name="Não, continuam encerradas", value=MANTER_PERGUNTAS),
            app_commands.Choice(name="Sim, todos podem responder de novo", value=LIBERAR_PERGUNTAS),
        ]
    )
    async def zerar(
        self, interaction: discord.Interaction, perguntas: app_commands.Choice[str]
    ) -> None:
        guild_id = str(interaction.guild_id)
        liberar_perguntas = perguntas.value == LIBERAR_PERGUNTAS

        def executar() -> str:
            placar.zerar_pontos(self.bot.conexao, guild_id, liberar_perguntas)
            if liberar_perguntas:
                return "Pontos zerados. Todas as perguntas voltaram para o jogo."
            return "Pontos zerados. As perguntas respondidas continuam encerradas."

        aviso = "Os pontos de TODOS vão voltar para 0. O ranking começa do zero."
        if liberar_perguntas:
            aviso += " Todas as perguntas voltam para o jogo."
        await self._pedir_confirmacao(interaction, aviso, executar)

    @app_commands.command(name="limite", description="Define o máximo de pontos por jogador")
    @app_commands.describe(pontos="O máximo. Deixe vazio para tirar o limite.")
    async def limite(
        self,
        interaction: discord.Interaction,
        pontos: app_commands.Range[int, 1] | None = None,
    ) -> None:
        placar.definir_limite(self.bot.conexao, str(interaction.guild_id), pontos)
        if pontos is None:
            texto = "Sem limite de pontos agora."
        else:
            texto = f"Limite: {pontos} pontos. Quem chegar nele não recebe mais perguntas."
        await interaction.response.send_message(texto, ephemeral=True)


class Placar(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.grupo = GrupoPlacar(bot)

    async def cog_load(self) -> None:
        self.bot.tree.add_command(self.grupo)

    async def cog_unload(self) -> None:
        self.bot.tree.remove_command(self.grupo.name)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Placar(bot))
