import sqlite3

import discord
from discord import app_commands
from discord.ext import commands

from quizcord import placar, repositorio
from quizcord.modelos import Pergunta
from quizcord.pontuacao import (
    TIPO_BOTOES,
    TIPO_LISTA,
    chegou_no_limite,
    conferir_alternativa,
    conferir_texto,
    pontos_ganhos,
)

LIMITE_ROTULO_BOTAO = 80
LIMITE_ROTULO_LISTA = 100
LIMITE_DE_CARACTERES_DA_RESPOSTA = 200
SEGUNDOS_PARA_RESPONDER = 300
TAMANHO_DO_RANKING = 10


def texto_da_resposta_certa(pergunta: Pergunta) -> str:
    if pergunta.resposta_correta is None:
        return pergunta.respostas_aceitas[0]
    return pergunta.alternativas[pergunta.resposta_correta]


def mensagem_do_resultado(pergunta: Pergunta, acertou: bool, pontos: int) -> str:
    if acertou:
        return f"✅ Acertou! +{pontos} ponto(s)."
    if pergunta.repetir_se_errar:
        return "❌ Errou. Esta pergunta pode voltar depois no /quiz."
    return f"❌ Errou. A resposta certa era: {texto_da_resposta_certa(pergunta)}"


def mensagem_da_pergunta(pergunta: Pergunta) -> str:
    return f"**{pergunta.enunciado}**\nVale {pergunta.pontos} ponto(s)."


async def registrar_resposta(
    interaction: discord.Interaction,
    conexao: sqlite3.Connection,
    pergunta: Pergunta,
    resposta_dada: str,
    acertou: bool,
) -> None:
    guild_id = str(interaction.guild_id)
    usuario_id = str(interaction.user.id)
    total_atual = placar.somar_pontos(conexao, guild_id, usuario_id)
    limite_de_pontos = placar.config_do_servidor(conexao, guild_id).limite_de_pontos
    pontos = pontos_ganhos(acertou, pergunta.pontos, total_atual, limite_de_pontos)
    try:
        repositorio.gravar_resposta(
            conexao,
            pergunta.id,
            guild_id,
            usuario_id,
            resposta_dada,
            acertou,
            pontos,
        )
    except repositorio.JaRespondeu:
        await interaction.response.edit_message(
            content="Você já respondeu esta pergunta.", view=None
        )
        return

    texto = mensagem_do_resultado(pergunta, acertou, pontos)
    await interaction.response.edit_message(content=texto, view=None)


class BotaoDeAlternativa(discord.ui.Button):
    def __init__(self, indice: int, texto: str) -> None:
        super().__init__(label=texto[:LIMITE_ROTULO_BOTAO], style=discord.ButtonStyle.primary)
        self.indice = indice

    async def callback(self, interaction: discord.Interaction) -> None:
        await self.view.responder_alternativa(interaction, self.indice)


class ListaDeAlternativas(discord.ui.Select):
    def __init__(self, alternativas: list[str]) -> None:
        opcoes = [
            discord.SelectOption(label=texto[:LIMITE_ROTULO_LISTA], value=str(indice))
            for indice, texto in enumerate(alternativas)
        ]
        super().__init__(placeholder="Escolha uma resposta", options=opcoes)

    async def callback(self, interaction: discord.Interaction) -> None:
        indice_escolhido = int(self.values[0])
        await self.view.responder_alternativa(interaction, indice_escolhido)


class BotaoDeResponderTexto(discord.ui.Button):
    def __init__(self) -> None:
        super().__init__(label="Responder", style=discord.ButtonStyle.primary)

    async def callback(self, interaction: discord.Interaction) -> None:
        formulario = FormularioDeResposta(self.view.conexao, self.view.pergunta)
        await interaction.response.send_modal(formulario)


class VisaoDaPergunta(discord.ui.View):
    def __init__(self, conexao: sqlite3.Connection, pergunta: Pergunta) -> None:
        super().__init__(timeout=SEGUNDOS_PARA_RESPONDER)
        self.conexao = conexao
        self.pergunta = pergunta
        self._montar_controles()

    def _montar_controles(self) -> None:
        if self.pergunta.tipo == TIPO_BOTOES:
            for indice, texto in enumerate(self.pergunta.alternativas):
                self.add_item(BotaoDeAlternativa(indice, texto))
            return

        if self.pergunta.tipo == TIPO_LISTA:
            self.add_item(ListaDeAlternativas(self.pergunta.alternativas))
            return

        self.add_item(BotaoDeResponderTexto())

    async def responder_alternativa(
        self, interaction: discord.Interaction, indice_escolhido: int
    ) -> None:
        acertou = conferir_alternativa(indice_escolhido, self.pergunta.resposta_correta)
        resposta_dada = self.pergunta.alternativas[indice_escolhido]
        await registrar_resposta(interaction, self.conexao, self.pergunta, resposta_dada, acertou)


class FormularioDeResposta(discord.ui.Modal, title="Sua resposta"):
    def __init__(self, conexao: sqlite3.Connection, pergunta: Pergunta) -> None:
        super().__init__()
        self.conexao = conexao
        self.pergunta = pergunta
        self.campo = discord.ui.TextInput(
            label="Resposta", max_length=LIMITE_DE_CARACTERES_DA_RESPOSTA
        )
        self.add_item(self.campo)

    async def on_submit(self, interaction: discord.Interaction) -> None:
        resposta_dada = self.campo.value
        acertou = conferir_texto(resposta_dada, self.pergunta.respostas_aceitas)
        await registrar_resposta(interaction, self.conexao, self.pergunta, resposta_dada, acertou)


class Jogador(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    @app_commands.command(name="quiz", description="Receba uma pergunta para responder")
    @app_commands.guild_only()
    async def quiz(self, interaction: discord.Interaction) -> None:
        guild_id = str(interaction.guild_id)
        usuario_id = str(interaction.user.id)

        total_atual = placar.somar_pontos(self.bot.conexao, guild_id, usuario_id)
        limite_de_pontos = placar.config_do_servidor(self.bot.conexao, guild_id).limite_de_pontos
        if chegou_no_limite(total_atual, limite_de_pontos):
            await interaction.response.send_message(
                f"Você chegou ao máximo de {limite_de_pontos} pontos. Não há mais perguntas.",
                ephemeral=True,
            )
            return

        pergunta = repositorio.sortear_pergunta_nao_respondida(
            self.bot.conexao, guild_id, usuario_id
        )
        if pergunta is None:
            await interaction.response.send_message(
                "Você já respondeu todas as perguntas. Volte mais tarde!", ephemeral=True
            )
            return

        visao = VisaoDaPergunta(self.bot.conexao, pergunta)
        await interaction.response.send_message(
            mensagem_da_pergunta(pergunta), view=visao, ephemeral=True
        )

    @app_commands.command(name="pontos", description="Mostra os pontos de um jogador")
    @app_commands.describe(usuario="Quem você quer ver (padrão: você)")
    @app_commands.guild_only()
    async def pontos(
        self, interaction: discord.Interaction, usuario: discord.Member | None = None
    ) -> None:
        alvo = usuario or interaction.user
        total = placar.somar_pontos(self.bot.conexao, str(interaction.guild_id), str(alvo.id))
        await interaction.response.send_message(
            f"{alvo.display_name} tem {total} ponto(s).", ephemeral=True
        )

    @app_commands.command(name="ranking", description="Mostra os 10 primeiros do servidor")
    @app_commands.guild_only()
    async def ranking(self, interaction: discord.Interaction) -> None:
        linhas = placar.montar_ranking(
            self.bot.conexao, str(interaction.guild_id), TAMANHO_DO_RANKING
        )
        if not linhas:
            await interaction.response.send_message("Ninguém pontuou ainda.", ephemeral=True)
            return

        textos = [
            f"{posicao}. <@{linha.usuario_id}> — {linha.pontos} ponto(s)"
            for posicao, linha in enumerate(linhas, start=1)
        ]
        await interaction.response.send_message(
            "**Ranking**\n" + "\n".join(textos),
            allowed_mentions=discord.AllowedMentions.none(),
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(Jogador(bot))
