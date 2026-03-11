import flet as ft
import sqlite3
from datetime import datetime
import calendar

# ==========================================
# 1. CAMADA DE DADOS (Model)
# ==========================================
def init_db():
    conn = sqlite3.connect("habitos_v2.db", check_same_thread=False)
    cursor = conn.cursor()
    cursor.execute('''CREATE TABLE IF NOT EXISTS atividades (id INTEGER PRIMARY KEY AUTOINCREMENT, nome TEXT NOT NULL)''')
    cursor.execute('''CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY AUTOINCREMENT, atividade_id INTEGER, quantidade INTEGER, data_execucao DATETIME, FOREIGN KEY(atividade_id) REFERENCES atividades(id) ON DELETE CASCADE)''')
    conn.commit()
    return conn

# ==========================================
# 2. CAMADA DE INTERFACE E LÓGICA (View & Controller)
# ==========================================
def main(page: ft.Page):
    # -- Configurações Mobile --
    page.title = "Habit Tracker"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = "#121212"
    page.padding = ft.Padding.only(left=15, right=15, top=10, bottom=10)

    conn = init_db()
    cursor = conn.cursor()

    filtro_atual = "Dia" 
    atividade_selecionada = None

    # -- Lógica de Dados --
    def get_total_filtrado(atividade_id, periodo):
        if periodo == "Dia": condicao = "date(data_execucao) = date('now', 'localtime')"
        elif periodo == "Semana": condicao = "strftime('%W', data_execucao) = strftime('%W', 'now', 'localtime') AND strftime('%Y', data_execucao) = strftime('%Y', 'now', 'localtime')"
        elif periodo == "Mês": condicao = "strftime('%Y-%m', data_execucao) = strftime('%Y-%m', 'now', 'localtime')"
        else: condicao = "strftime('%Y', data_execucao) = strftime('%Y', 'now', 'localtime')"
        cursor.execute(f"SELECT SUM(quantidade) FROM logs WHERE atividade_id = ? AND {condicao}", (atividade_id,))
        resultado = cursor.fetchone()[0]
        return resultado if resultado else 0

    def registrar_log(atividade_id, quantidade, data_str=None):
        data_str = data_str + " 12:00:00" if data_str else datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO logs (atividade_id, quantidade, data_execucao) VALUES (?, ?, ?)", (atividade_id, int(quantidade), data_str))
        conn.commit()
        atualizar_lista()

    # ==========================================
    # DIALOG DE ESTATÍSTICAS E GRÁFICO
    # ==========================================
    stats_atividade_id = None
    titulo_stats = ft.Text("", size=20, weight=ft.FontWeight.W_800, color=ft.Colors.CYAN_300)
    
    input_dia = ft.TextField(border_radius=8, filled=True, bgcolor="#2A2A2A", dense=True, expand=True)
    texto_resumo_dia = ft.Text("", color=ft.Colors.CYAN_200, weight=ft.FontWeight.BOLD, size=14)
    
    input_mes = ft.TextField(border_radius=8, filled=True, bgcolor="#2A2A2A", dense=True, expand=True)
    texto_resumo_mes = ft.Text("", color=ft.Colors.PURPLE_200, weight=ft.FontWeight.BOLD, size=14)
    
    container_grafico = ft.Row(
        scroll=ft.ScrollMode.ADAPTIVE, 
        height=140, 
        vertical_alignment=ft.CrossAxisAlignment.END, 
        alignment=ft.MainAxisAlignment.CENTER, # Centraliza as barras
        spacing=10
    )

    def processar_stats(e):
        if not stats_atividade_id: return
        
        dia_buscado = input_dia.value
        if dia_buscado:
            cursor.execute("SELECT SUM(quantidade) FROM logs WHERE atividade_id = ? AND date(data_execucao) = ?", (stats_atividade_id, dia_buscado))
            total_dia = cursor.fetchone()[0] or 0
            texto_resumo_dia.value = f"Total no dia {dia_buscado}: {total_dia}"
        
        mes_buscado = input_mes.value
        if mes_buscado:
            cursor.execute('''
                SELECT strftime('%d', data_execucao), SUM(quantidade)
                FROM logs
                WHERE atividade_id = ? AND strftime('%Y-%m', data_execucao) = ?
                GROUP BY strftime('%d', data_execucao)
                ORDER BY strftime('%d', data_execucao)
            ''', (stats_atividade_id, mes_buscado))
            dados = cursor.fetchall()
            container_grafico.controls.clear()
            
            if not dados:
                texto_resumo_mes.value = "Nenhum dado neste mês."
            else:
                total_mes = sum([d[1] for d in dados])
                try:
                    ano, mes = map(int, mes_buscado.split('-'))
                    hoje = datetime.now()
                    divisor = hoje.day if (ano == hoje.year and mes == hoje.month) else calendar.monthrange(ano, mes)[1]
                    texto_resumo_mes.value = f"Total: {total_mes}  |  Média: {(total_mes / divisor):.2f}/dia"
                except:
                    texto_resumo_mes.value = "Erro no cálculo"
                
                max_y = max([d[1] for d in dados])
                if max_y == 0: max_y = 1
                
                for dia_str, qtd in dados:
                    altura_barra = max((qtd / max_y) * 100, 4)
                    coluna_barra = ft.Column([
                        ft.Text(str(qtd), size=11, color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
                        ft.Container(
                            width=18, 
                            height=altura_barra, 
                            border_radius=ft.BorderRadius.vertical(top=6, bottom=2),
                            bgcolor=ft.Colors.PURPLE_500, 
                            shadow=ft.BoxShadow(spread_radius=1, blur_radius=6, color=ft.Colors.with_opacity(0.5, ft.Colors.PURPLE_400))
                        ),
                        ft.Text(dia_str, size=10, color=ft.Colors.GREY_500)
                    ], alignment=ft.MainAxisAlignment.END, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=2)
                    container_grafico.controls.append(coluna_barra)
        page.update()

    def fechar_dialog(dialog):
        dialog.open = False
        page.update()

    def abrir_stats(e, ativ_id, ativ_nome):
        nonlocal stats_atividade_id
        stats_atividade_id = ativ_id
        titulo_stats.value = f"{ativ_nome}"
        hoje = datetime.now()
        input_dia.value = hoje.strftime("%Y-%m-%d")
        input_mes.value = hoje.strftime("%Y-%m")
        processar_stats(None)
        
        dialog_stats.open = True
        if dialog_stats not in page.overlay: page.overlay.append(dialog_stats)
        page.update()

    dialog_stats = ft.AlertDialog(
        title=titulo_stats,
        bgcolor="#1E1E1E",
        shape=ft.RoundedRectangleBorder(radius=16),
        content=ft.Container(
            width=320,
            content=ft.Column([
                ft.Text("Visão Diária", size=13, weight=ft.FontWeight.W_600, color=ft.Colors.GREY_400),
                ft.Row([input_dia, ft.IconButton(icon=ft.Icons.SEARCH, on_click=processar_stats, icon_color=ft.Colors.CYAN_400, bgcolor="#2A2A2A")]),
                texto_resumo_dia,
                ft.Divider(color="#2A2A2A", height=15),
                ft.Text("Análise Mensal", size=13, weight=ft.FontWeight.W_600, color=ft.Colors.GREY_400),
                ft.Row([input_mes, ft.IconButton(icon=ft.Icons.SEARCH, on_click=processar_stats, icon_color=ft.Colors.PURPLE_400, bgcolor="#2A2A2A")]),
                texto_resumo_mes,
                ft.Container(content=container_grafico, padding=ft.Padding.only(top=10))
            ], tight=True, scroll=ft.ScrollMode.ADAPTIVE)
        ),
        actions=[ft.TextButton("Fechar", on_click=lambda e: fechar_dialog(dialog_stats), style=ft.ButtonStyle(color=ft.Colors.GREY_300))]
    )

    # ==========================================
    # CRUD E UI PRINCIPAL
    # ==========================================
    lista_atividades = ft.ListView(expand=True, spacing=12)
    
    input_nova_atividade = ft.TextField(
        hint_text="Criar novo hábito...", 
        expand=True, 
        border_radius=25, 
        filled=True, 
        bgcolor="#1E1E1E",
        border_color=ft.Colors.TRANSPARENT,
        content_padding=ft.Padding.only(left=20, right=20)
    )

    edit_nome = ft.TextField(label="Nome", border_radius=8, filled=True, bgcolor="#2A2A2A", dense=True)
    edit_qtd_manual = ft.TextField(label="Quantidade", value="1", keyboard_type=ft.KeyboardType.NUMBER, border_radius=8, filled=True, bgcolor="#2A2A2A", dense=True)
    edit_data_hist = ft.TextField(label="Data", value=datetime.now().strftime("%Y-%m-%d"), border_radius=8, filled=True, bgcolor="#2A2A2A", dense=True)

    def abrir_opcoes(e, ativ_id, ativ_nome):
        nonlocal atividade_selecionada
        atividade_selecionada = ativ_id
        edit_nome.value = ativ_nome
        edit_qtd_manual.value = "1"
        edit_data_hist.value = datetime.now().strftime("%Y-%m-%d")
        dialog_opcoes.open = True
        if dialog_opcoes not in page.overlay: page.overlay.append(dialog_opcoes)
        page.update()

    def salvar_opcoes(e):
        cursor.execute("UPDATE atividades SET nome = ? WHERE id = ?", (edit_nome.value, atividade_selecionada))
        qtd = int(edit_qtd_manual.value)
        if qtd != 0: registrar_log(atividade_selecionada, qtd, edit_data_hist.value)
        conn.commit()
        fechar_dialog(dialog_opcoes)
        atualizar_lista()

    def excluir_atividade(e):
        cursor.execute("DELETE FROM atividades WHERE id = ?", (atividade_selecionada,))
        cursor.execute("DELETE FROM logs WHERE atividade_id = ?", (atividade_selecionada,))
        conn.commit()
        fechar_dialog(dialog_opcoes)
        atualizar_lista()

    dialog_opcoes = ft.AlertDialog(
        title=ft.Text("Ajustes", weight=ft.FontWeight.W_800),
        bgcolor="#1E1E1E",
        shape=ft.RoundedRectangleBorder(radius=16),
        content=ft.Column([
            edit_nome, ft.Divider(color="transparent", height=5),
            ft.Text("Histórico Manual", weight=ft.FontWeight.BOLD, color=ft.Colors.GREY_400),
            edit_qtd_manual, edit_data_hist,
        ], tight=True),
        actions=[
            ft.TextButton("Excluir", on_click=excluir_atividade, icon=ft.Icons.DELETE_OUTLINE, icon_color=ft.Colors.RED_400),
            ft.Button("Salvar", on_click=salvar_opcoes, bgcolor=ft.Colors.CYAN_700, color=ft.Colors.WHITE)
        ]
    )

    def adicionar_atividade(e):
        if input_nova_atividade.value:
            cursor.execute("INSERT INTO atividades (nome) VALUES (?)", (input_nova_atividade.value,))
            conn.commit()
            input_nova_atividade.value = ""
            atualizar_lista()

    def mudar_filtro(e):
        nonlocal filtro_atual
        filtro_atual = seletor_filtro.value
        atualizar_lista()

    seletor_filtro = ft.Dropdown(
        value="Dia",
        options=[ft.DropdownOption("Dia"), ft.DropdownOption("Semana"), ft.DropdownOption("Mês"), ft.DropdownOption("Ano")],
        on_select=mudar_filtro,
        width=110, height=35, text_size=13, border_radius=8, filled=True, bgcolor="#2A2A2A", border_color="transparent",
        content_padding=ft.Padding.only(left=10, right=5, top=2, bottom=2)
    )

    page.appbar = ft.AppBar(
        title=ft.Text("Hábitos", weight=ft.FontWeight.W_800, size=22, color=ft.Colors.WHITE),
        center_title=False,
        bgcolor="#121212",
        elevation=0,
        actions=[
            ft.Container(content=seletor_filtro, padding=ft.Padding.only(right=15, top=10, bottom=10))
        ]
    )

    def atualizar_lista():
        lista_atividades.controls.clear()
        cursor.execute("SELECT id, nome FROM atividades")
        
        for linha in cursor.fetchall():
            ativ_id, ativ_nome = linha
            total = get_total_filtrado(ativ_id, filtro_atual)
            
            lista_atividades.controls.append(
                ft.Container(
                    padding=15,
                    border_radius=15,
                    bgcolor="#1E1E1E", 
                    border=ft.Border.all(1, "#2A2A2A"), 
                    content=ft.Row(
                        controls=[
                            ft.Column([
                                ft.Text(ativ_nome, size=18, weight=ft.FontWeight.W_700, color=ft.Colors.WHITE),
                                ft.Text(f"Total ({filtro_atual}): {total}", color=ft.Colors.CYAN_300, size=13),
                            ], expand=True),
                            
                            ft.Row([
                                ft.IconButton(icon=ft.Icons.ADD_CIRCLE_ROUNDED, icon_color=ft.Colors.CYAN_500, icon_size=34, on_click=lambda e, id=ativ_id: registrar_log(id, 1)),
                                ft.IconButton(icon=ft.Icons.BAR_CHART_ROUNDED, icon_color=ft.Colors.PURPLE_400, icon_size=24, on_click=lambda e, id=ativ_id, nome=ativ_nome: abrir_stats(e, id, nome)),
                                ft.IconButton(icon=ft.Icons.MORE_VERT_ROUNDED, icon_color=ft.Colors.GREY_500, icon_size=20, on_click=lambda e, id=ativ_id, nome=ativ_nome: abrir_opcoes(e, id, nome))
                            ], spacing=0)
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN
                    )
                )
            )
        page.update()

    page.add(
        ft.Column([
            lista_atividades, 
            ft.Container(
                padding=ft.Padding.only(top=5, bottom=40),
                content=ft.Row([
                    input_nova_atividade, 
                    ft.FloatingActionButton(icon=ft.Icons.ADD, on_click=adicionar_atividade, bgcolor=ft.Colors.CYAN_600)
                ])
            )
        ], expand=True)
    )

    atualizar_lista()

ft.run(main)