"""Parte 2: interface simples de cadastro da estrutura de OKRs."""

import sqlite3
from pathlib import Path
from okr_core import OKRCore
from okr_analytics import OKRAnalytics

BASE = Path(__file__).resolve().parent
ARQUIVO = BASE / "dados" / "axes_okr.db"


def inteiro(mensagem):
    return int(input(mensagem).strip())


def responsavel():
    valor = input("ID do responsável (vazio para nenhum): ").strip()
    return int(valor) if valor else None


def editar(sistema):
    tabela = input("Editar (areas, colaboradores, objetivos, krs): ").strip().lower()
    if tabela not in {"areas", "colaboradores", "objetivos", "krs"}:
        raise ValueError("Tipo inválido.")
    mostrar_registros(sistema, tabela)
    id = inteiro("ID: ")
    if tabela == "areas":
        sistema.editar_area(id, input("Nome: "))
    elif tabela == "colaboradores":
        mostrar_registros(sistema, "areas")
        sistema.editar_colaborador(id, input("Nome: "), inteiro("ID da área: "))
    elif tabela == "objetivos":
        for tipo in ("areas", "ciclos", "colaboradores"):
            mostrar_registros(sistema, tipo)
        sistema.editar_objetivo(id, input("Título: "), inteiro("ID da área: "),
                               inteiro("ID do ciclo: "), responsavel())
    else:
        for tipo in ("objetivos", "colaboradores"):
            mostrar_registros(sistema, tipo)
        sistema.editar_kr(id, input("Descrição: "), inteiro("ID do objetivo: "),
                         input("Valor inicial: ").replace(",", "."), input("Meta: ").replace(",", "."),
                         input("Unidade: "), input("Direção: ").strip().lower(), responsavel())
    print("Registro atualizado.")


def mostrar_registros(sistema, tabela):
    registros = sistema.listar(tabela)
    if not registros:
        print("Nenhum registro cadastrado.")
    for registro in registros:
        print(registro)


def executar():
    sistema = OKRCore(ARQUIVO)
    print("\n=== AXES OKR CORE — PARTE 2 ===")
    print("Utilize apenas dados fictícios nesta versão de estudos.")

    while True:
        print("\nCadastros: 1. Área  2. Colaborador  3. Ciclo  4. Objetivo  5. KR")
        print("Consultas: 6. Registros  7. Check-in  8. Histórico  11. Progresso  12. Analytics")
        print("Gestão: 9. Editar  10. Excluir  0. Sair")
        opcao = input("Escolha: ").strip()
        try:
            if opcao == "1":
                numero = sistema.cadastrar_area(input("Área: "))
            elif opcao == "2":
                mostrar_registros(sistema, "areas")
                numero = sistema.cadastrar_colaborador(
                    input("Nome fictício: "), inteiro("ID da área: ")
                )
            elif opcao == "3":
                numero = sistema.cadastrar_ciclo(inteiro("Ano: "), inteiro("Trimestre (1-4): "))
            elif opcao == "4":
                mostrar_registros(sistema, "areas")
                mostrar_registros(sistema, "ciclos")
                mostrar_registros(sistema, "colaboradores")
                numero = sistema.cadastrar_objetivo(
                    input("Objetivo: "), inteiro("ID da área: "), inteiro("ID do ciclo: "), responsavel()
                )
            elif opcao == "5":
                mostrar_registros(sistema, "objetivos")
                mostrar_registros(sistema, "colaboradores")
                numero = sistema.cadastrar_kr(
                    input("Descrição do KR: "), inteiro("ID do objetivo: "),
                    float(input("Valor inicial: ").replace(",", ".")),
                    float(input("Meta: ").replace(",", ".")),
                    input("Unidade (%, dias, R$ etc.): "),
                    input("Direção (aumentar/diminuir): ").strip().lower(),
                    responsavel(),
                )
            elif opcao == "6":
                print("Tabelas: areas, colaboradores, ciclos, objetivos, krs")
                mostrar_registros(sistema, input("Tabela: ").strip().lower())
                continue
            elif opcao == "7":
                mostrar_registros(sistema, "krs")
                numero = sistema.registrar_checkin(
                    inteiro("ID do KR: "), inteiro("Ano: "), inteiro("Mês: "),
                    input("Valor realizado: ").replace(",", "."),
                    input("Observação (opcional): "),
                )
            elif opcao == "8":
                mostrar_registros(sistema, "krs")
                historico = sistema.historico_checkins(inteiro("ID do KR: "))
                if not historico:
                    print("Nenhum check-in cadastrado.")
                for registro in historico:
                    print(f"{registro['ano']}-{registro['mes']:02d}: "
                          f"{registro['valor_realizado']} | progresso: {registro['progresso']:.2f}% | "
                          f"observação: {registro['observacao'] or '-'} | "
                          f"registrado em: {registro['data_registro']} (UTC)")
                continue
            elif opcao == "9":
                editar(sistema)
                continue
            elif opcao == "10":
                tabela = input("Excluir (areas, colaboradores, objetivos, krs): ").strip().lower()
                if tabela not in {"areas", "colaboradores", "objetivos", "krs"}:
                    raise ValueError("Tipo inválido.")
                mostrar_registros(sistema, tabela)
                id = inteiro("ID: ")
                if input("Confirmar exclusão? (S/N): ").strip().upper() == "S":
                    sistema.excluir(tabela, id)
                    print("Registro excluído.")
                else:
                    print("Exclusão cancelada.")
                continue
            elif opcao == "11":
                tabela = input("Progresso (krs, objetivos, areas, ciclos): ").strip().lower()
                if tabela not in {"krs", "objetivos", "areas", "ciclos"}:
                    raise ValueError("Tipo inválido.")
                mostrar_registros(sistema, tabela)
                resultado = sistema.progresso(tabela, inteiro("ID: "))
                valor = resultado["progresso"]
                print(f"Progresso: {f'{valor:.2f}%' if valor is not None else '-'} | "
                      f"{resultado['status']} | KRs com check-in: "
                      f"{resultado['krs_com_checkin']}/{resultado['krs_total']} | "
                      f"KRs sem check-in: {resultado['krs_sem_checkin']}")
                continue
            elif opcao == "12":
                referencia = input("Data de referência (AAAA-MM-DD; vazio para hoje): ").strip()
                analise = OKRAnalytics(sistema).analisar(referencia or None)
                print("Resumo executivo:", analise["resumo"])
                for titulo, chave in (("Por área", "areas"), ("Por ciclo", "ciclos"), ("KRs", "krs")):
                    print(titulo + ":")
                    for item in analise[chave]:
                        print(item)
                continue
            elif opcao == "0":
                print("Até a próxima!")
                break
            else:
                print("Opção inválida.")
                continue
            print(f"Cadastro realizado! ID criado: {numero}")
        except sqlite3.IntegrityError as erro:
            if opcao == "7" and getattr(erro, "sqlite_errorname", "") == "SQLITE_CONSTRAINT_UNIQUE":
                print("ERRO: Já existe um check-in para este KR neste mês.")
            else:
                print(f"ERRO: {erro}")
        except ValueError as erro:
            print(f"ERRO: {erro}")


if __name__ == "__main__":
    executar()
