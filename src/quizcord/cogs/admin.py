import sqlite3

import discord
from discord import app_commands
from discord.ext import commands

from quizcord import repositorio
from quizcord.cogs.permissoes import GrupoDeAdmin
from quizcord.importacao import nova_pergunta_do_formulario, perguntas_do_json
from quizcord.modelos import PerguntaInvalida
from quizcord.pontuacao import TIPO_BOTOES, TIPO_LISTA, TIPO_TEXTO

TAMANHO_MAXIMO_DO_ARQUIVO = 1_000_000
LIMITE_DE_CARACTERES_DA_MENSAGEM = 1900
TAMANHO_DO_TRECHO_DO_ENUNCIADO = 60
ACABOU_SE_ERRAR = "acabou"
REPETIR_SE_ERRAR = "repetir"


class FormularioDePergunta(discord.ui.Modal, title="Nova pergunta"):
    def __init__(self, conexao: sqlite3.Connection, tipo: str, repetir_se_errar: bool) -> None:
        super().__init__()
        self.conexao = conexao
        self.tipo = tipo
        self.repetir_se_errar = repetir_se_errar

        self.enunciado = discord.ui.TextInput(
            label="Enunciado", style=discord.TextStyle.paragraph, max_length=1000
        )
        self.add_item(self.enunciado)

        self.linhas = discord.ui.TextInput(
            label=self._rotulo_das_linhas(),
            style=discord.TextStyle.paragraph,
            max_length=1500,
        )
        self.add_item(self.linhas)

        self.numero_da_correta = discord.ui.TextInput(
            label="Número da alternativa certa", max_length=2, required=False
        )
        if tipo != TIPO_TEXTO:
            self.add_item(self.numero_da_correta)

        self.pontos = discord.ui.TextInput(label="Pontos", default="1", max_length=3)
        self.add_item(self.pontos)

    def _rotulo_das_linhas(self) -> str:
        if self.tipo == TIPO_TEXTO:
            return "Respostas aceitas (uma por linha)"
        return "Alternativas (uma por linha)"

    async def on_submit(self, interaction: discord.Interaction) -> None:
        try:
            nova = nova_pergunta_do_formulario(
                self.tipo,
                self.enunciado.value,
                self.linhas.value,
                self.numero_da_correta.value,
                self.pontos.value,
                self.repetir_se_errar,
            )
            pergunta_id = repositorio.criar_pergunta(self.conexao, nova)
        except PerguntaInvalida as erro:
            await interaction.response.send_message(f"Não cadastrei: {erro}", ephemeral=True)
            return

        await interaction.response.send_message(
            f"Pergunta {pergunta_id} cadastrada.", ephemeral=True
        )


class GrupoPergunta(GrupoDeAdmin):
    def __init__(self, bot: commands.Bot) -> None:
        super().__init__(bot, "pergunta", "Gerenciar as perguntas do quiz")

    @app_commands.command(name="add", description="Cadastra uma pergunta")
    @app_commands.describe(
        tipo="Como o jogador vai responder",
        se_errar="O que acontece quando o jogador erra",
    )
    @app_commands.choices(
        tipo=[
            app_commands.Choice(name="Botões (2 a 5 alternativas)", value=TIPO_BOTOES),
            app_commands.Choice(name="Lista (2 a 25 alternativas)", value=TIPO_LISTA),
            app_commands.Choice(name="Texto digitado", value=TIPO_TEXTO),
        ],
        se_errar=[
            app_commands.Choice(name="Acabou, não responde de novo", value=ACABOU_SE_ERRAR),
            app_commands.Choice(name="Pode tentar de novo depois", value=REPETIR_SE_ERRAR),
        ],
    )
    async def add(
        self,
        interaction: discord.Interaction,
        tipo: app_commands.Choice[str],
        se_errar: app_commands.Choice[str] | None = None,
    ) -> None:
        repetir_se_errar = se_errar is not None and se_errar.value == REPETIR_SE_ERRAR
        formulario = FormularioDePergunta(self.bot.conexao, tipo.value, repetir_se_errar)
        await interaction.response.send_modal(formulario)

    @app_commands.command(name="listar", description="Lista as perguntas cadastradas")
    async def listar(self, interaction: discord.Interaction) -> None:
        perguntas = repositorio.listar_perguntas(self.bot.conexao)
        if not perguntas:
            await interaction.response.send_message("Nenhuma pergunta cadastrada.", ephemeral=True)
            return

        linhas = []
        for pergunta in perguntas:
            situacao = "ativa" if pergunta.ativa else "desativada"
            if pergunta.repetir_se_errar:
                situacao += ", repete se errar"
            trecho = pergunta.enunciado[:TAMANHO_DO_TRECHO_DO_ENUNCIADO]
            linhas.append(f"`{pergunta.id}` {pergunta.tipo} ({situacao}): {trecho}")

        texto = "\n".join(linhas)[:LIMITE_DE_CARACTERES_DA_MENSAGEM]
        await interaction.response.send_message(texto, ephemeral=True)

    @app_commands.command(name="desativar", description="Desativa uma pergunta")
    @app_commands.describe(pergunta_id="Número da pergunta (veja em /pergunta listar)")
    async def desativar(self, interaction: discord.Interaction, pergunta_id: int) -> None:
        encontrou = repositorio.desativar_pergunta(self.bot.conexao, pergunta_id)
        if encontrou:
            texto = f"Pergunta {pergunta_id} desativada."
        else:
            texto = f"Não achei a pergunta {pergunta_id}."
        await interaction.response.send_message(texto, ephemeral=True)

    @app_commands.command(name="importar", description="Importa perguntas de um arquivo JSON")
    @app_commands.describe(arquivo="Arquivo .json no formato do perguntas.exemplo.json")
    async def importar(self, interaction: discord.Interaction, arquivo: discord.Attachment) -> None:
        if arquivo.size > TAMANHO_MAXIMO_DO_ARQUIVO:
            await interaction.response.send_message("O arquivo passa de 1 MB.", ephemeral=True)
            return

        conteudo = await arquivo.read()
        try:
            perguntas = perguntas_do_json(conteudo)
        except PerguntaInvalida as erro:
            texto = f"Não importei nada: {erro}"[:LIMITE_DE_CARACTERES_DA_MENSAGEM]
            await interaction.response.send_message(texto, ephemeral=True)
            return

        for nova in perguntas:
            repositorio.criar_pergunta(self.bot.conexao, nova)

        await interaction.response.send_message(
            f"{len(perguntas)} pergunta(s) importada(s).", ephemeral=True
        )


class Admin(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self.grupo = GrupoPergunta(bot)

    async def cog_load(self) -> None:
        self.bot.tree.add_command(self.grupo)

    async def cog_unload(self) -> None:
        self.bot.tree.remove_command(self.grupo.name)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Admin(bot))
