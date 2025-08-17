import pandas as pd
import pdfplumber
from typing import Dict, List, Tuple, Optional
import re
from datetime import datetime

class DataProcessor:
    """Classe responsável pelo processamento de dados do QuantifyMe"""
    
    # Categorias padrão
    TIME_CATEGORIES = {
        'plantao_hec': 'Plantões HEC',
        'plantao_hrec': 'Plantões HREC', 
        'pericia': 'Perícia',
        'administracao_empresa': 'Administração Empresa',
        'atendimento_domiciliar': 'Atendimento Domiciliar',
        'deslocamento': 'Deslocamento',
        'sono': 'Sono',
        'familia': 'Família',
        'lazer': 'Lazer',
        'estudo': 'Estudo',
        'tarefas_domesticas': 'Tarefas Domésticas',
        'outros': 'Outros'
    }
    
    REVENUE_CATEGORIES = {
        'salario_hec': 'Salário HEC',
        'salario_hrec': 'Salário HREC',
        'pericia': 'Perícia',
        'atendimento_domiciliar': 'Atendimento Domiciliar',
        'outros': 'Outros'
    }
    
    EXPENSE_CATEGORIES = {
        'moradia': 'Moradia',
        'saude': 'Saúde',
        'educacao': 'Educação',
        'mercado': 'Mercado',
        'automovel': 'Automóvel',
        'lazer': 'Lazer',
        'outros': 'Outros'
    }
    
    def __init__(self):
        pass
    
    def extract_pdf_data(self, pdf_path: str) -> Dict:
        """Extrai dados financeiros de um PDF do Mobills"""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                text = ""
                for page in pdf.pages:
                    text += page.extract_text() or ""
                
                # Extrair receitas e despesas usando regex
                receitas = self._extract_financial_data(text, "receita")
                despesas = self._extract_financial_data(text, "despesa")
                
                return {
                    'receitas': receitas,
                    'despesas': despesas,
                    'success': True
                }
        except Exception as e:
            return {
                'error': str(e),
                'success': False
            }
    
    def _extract_financial_data(self, text: str, data_type: str) -> List[Dict]:
        """Extrai dados financeiros do texto do PDF"""
        # Padrões regex para encontrar valores monetários
        money_pattern = r'R\$\s*(\d{1,3}(?:\.\d{3})*(?:,\d{2})?)'
        
        # Buscar por padrões comuns de categorias
        categories_found = []
        
        # Exemplo de extração simples - pode ser refinado
        lines = text.split('\n')
        for line in lines:
            if 'R$' in line:
                # Tentar extrair categoria e valor
                money_matches = re.findall(money_pattern, line)
                if money_matches:
                    # Converter valor brasileiro para float
                    value_str = money_matches[0].replace('.', '').replace(',', '.')
                    try:
                        value = float(value_str)
                        # Determinar categoria baseada no contexto
                        category = self._determine_category(line, data_type)
                        if category:
                            categories_found.append({
                                'category': category,
                                'amount': value,
                                'description': line.strip()
                            })
                    except ValueError:
                        continue
        
        return categories_found
    
    def _determine_category(self, line: str, data_type: str) -> Optional[str]:
        """Determina a categoria baseada no conteúdo da linha"""
        line_lower = line.lower()
        
        if data_type == "receita":
            if any(word in line_lower for word in ['salario', 'hec']):
                return 'salario_hec'
            elif any(word in line_lower for word in ['hrec']):
                return 'salario_hrec'
            elif any(word in line_lower for word in ['pericia']):
                return 'pericia'
            else:
                return 'outros'
        
        elif data_type == "despesa":
            if any(word in line_lower for word in ['aluguel', 'moradia', 'casa']):
                return 'moradia'
            elif any(word in line_lower for word in ['saude', 'medico', 'hospital']):
                return 'saude'
            elif any(word in line_lower for word in ['mercado', 'supermercado', 'alimentacao']):
                return 'mercado'
            elif any(word in line_lower for word in ['combustivel', 'carro', 'automovel']):
                return 'automovel'
            elif any(word in line_lower for word in ['lazer', 'entretenimento']):
                return 'lazer'
            else:
                return 'outros'
        
        return None
    
    def calculate_kpis(self, time_data: List[Dict], financial_data: List[Dict]) -> Dict:
        """Calcula os KPIs baseado nos dados de tempo e financeiros"""
        
        # Converter para DataFrames para facilitar cálculos
        time_df = pd.DataFrame(time_data)
        financial_df = pd.DataFrame(financial_data)
        
        # Separar receitas e despesas
        receitas = financial_df[financial_df['type'] == 'receita']
        despesas = financial_df[financial_df['type'] == 'despesa']
        
        # Cálculos básicos
        total_receita = receitas['amount'].sum() if not receitas.empty else 0
        total_despesa = despesas['amount'].sum() if not despesas.empty else 0
        saldo_final = total_receita - total_despesa
        margem = (saldo_final / total_receita * 100) if total_receita > 0 else 0
        
        # Cálculos de tempo
        trabalho_categories = ['plantao_hec', 'plantao_hrec', 'pericia', 'administracao_empresa', 
                              'atendimento_domiciliar', 'deslocamento']
        qualidade_categories = ['sono', 'familia', 'lazer', 'estudo', 'tarefas_domesticas', 'outros']
        
        trabalho_hours = time_df[time_df['category'].isin(trabalho_categories)]['hours'].sum() if not time_df.empty else 0
        qualidade_hours = time_df[time_df['category'].isin(qualidade_categories)]['hours'].sum() if not time_df.empty else 0
        total_hours = trabalho_hours + qualidade_hours
        
        # Valor médio da hora
        valor_hora_medio = total_receita / trabalho_hours if trabalho_hours > 0 else 0
        
        # Índices
        indice_equilibrio = (qualidade_hours / trabalho_hours * 100) if trabalho_hours > 0 else 0
        indice_desgaste = (trabalho_hours / total_hours * 100) if total_hours > 0 else 0
        indice_suficiencia = (saldo_final / total_receita * 100) if total_receita > 0 else 0
        
        # Valor da hora por categoria
        valor_hora_hec = 0
        valor_hora_hrec = 0
        valor_hora_pericia = 0
        
        if not time_df.empty and not receitas.empty:
            hec_hours = time_df[time_df['category'] == 'plantao_hec']['hours'].sum()
            hrec_hours = time_df[time_df['category'] == 'plantao_hrec']['hours'].sum()
            pericia_hours = time_df[time_df['category'] == 'pericia']['hours'].sum()
            
            hec_receita = receitas[receitas['category'] == 'salario_hec']['amount'].sum()
            hrec_receita = receitas[receitas['category'] == 'salario_hrec']['amount'].sum()
            pericia_receita = receitas[receitas['category'] == 'pericia']['amount'].sum()
            
            valor_hora_hec = hec_receita / hec_hours if hec_hours > 0 else 0
            valor_hora_hrec = hrec_receita / hrec_hours if hrec_hours > 0 else 0
            valor_hora_pericia = pericia_receita / pericia_hours if pericia_hours > 0 else 0
        
        return {
            'total_receita': total_receita,
            'total_despesa': total_despesa,
            'saldo_final': saldo_final,
            'margem_percentual': margem,
            'total_horas': total_hours,
            'horas_trabalho': trabalho_hours,
            'horas_qualidade': qualidade_hours,
            'valor_hora_medio': valor_hora_medio,
            'valor_hora_hec': valor_hora_hec,
            'valor_hora_hrec': valor_hora_hrec,
            'valor_hora_pericia': valor_hora_pericia,
            'indice_equilibrio': indice_equilibrio,
            'indice_desgaste': indice_desgaste,
            'indice_suficiencia': indice_suficiencia
        }
    
    def generate_dashboard_data(self, time_data: List[Dict], financial_data: List[Dict], kpis: Dict) -> Dict:
        """Gera dados formatados para o dashboard"""
        
        # Converter para DataFrames
        time_df = pd.DataFrame(time_data)
        financial_df = pd.DataFrame(financial_data)
        
        # Breakdown de tempo
        time_breakdown = []
        if not time_df.empty:
            time_summary = time_df.groupby('category')['hours'].sum().reset_index()
            total_time = time_summary['hours'].sum()
            
            for _, row in time_summary.iterrows():
                percentage = (row['hours'] / total_time * 100) if total_time > 0 else 0
                time_breakdown.append({
                    'category': self.TIME_CATEGORIES.get(row['category'], row['category']),
                    'hours': row['hours'],
                    'percentage': round(percentage, 1)
                })
        
        # Breakdown financeiro
        revenue_breakdown = []
        expense_breakdown = []
        
        if not financial_df.empty:
            receitas = financial_df[financial_df['type'] == 'receita']
            despesas = financial_df[financial_df['type'] == 'despesa']
            
            if not receitas.empty:
                revenue_summary = receitas.groupby('category')['amount'].sum().reset_index()
                total_revenue = revenue_summary['amount'].sum()
                
                for _, row in revenue_summary.iterrows():
                    percentage = (row['amount'] / total_revenue * 100) if total_revenue > 0 else 0
                    revenue_breakdown.append({
                        'category': self.REVENUE_CATEGORIES.get(row['category'], row['category']),
                        'amount': row['amount'],
                        'percentage': round(percentage, 1)
                    })
            
            if not despesas.empty:
                expense_summary = despesas.groupby('category')['amount'].sum().reset_index()
                total_expense = expense_summary['amount'].sum()
                
                for _, row in expense_summary.iterrows():
                    percentage = (row['amount'] / total_expense * 100) if total_expense > 0 else 0
                    expense_breakdown.append({
                        'category': self.EXPENSE_CATEGORIES.get(row['category'], row['category']),
                        'amount': row['amount'],
                        'percentage': round(percentage, 1)
                    })
        
        # Alertas
        alerts = []
        if kpis.get('indice_equilibrio', 0) < 20:
            alerts.append("⚠️ Qualidade < 20% - alerta de desequilíbrio")
        if kpis.get('indice_desgaste', 0) > 60:
            alerts.append("⚠️ Desgaste > 60% - alerta de risco de exaustão")
        if kpis.get('margem_percentual', 0) < 0:
            alerts.append("⚠️ Margem < 0% - déficit")
        
        return {
            'summary': {
                'total_hours': kpis.get('total_horas', 0),
                'total_revenue': kpis.get('total_receita', 0),
                'total_expenses': kpis.get('total_despesa', 0),
                'margin_percentage': kpis.get('margem_percentual', 0)
            },
            'time_breakdown': time_breakdown,
            'revenue_breakdown': revenue_breakdown,
            'expense_breakdown': expense_breakdown,
            'kpis': kpis,
            'alerts': alerts
        }

