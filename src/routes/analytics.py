from flask import Blueprint, request, jsonify
from werkzeug.utils import secure_filename
import os
from datetime import datetime
from src.models.user import db
from src.models.monthly_report import MonthlyReport, TimeData, FinancialData, KPI, UploadedFile
from src.services.data_processor import DataProcessor

analytics_bp = Blueprint('analytics', __name__)
data_processor = DataProcessor()

UPLOAD_FOLDER = 'uploads'
ALLOWED_EXTENSIONS = {'pdf', 'png', 'jpg', 'jpeg'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

@analytics_bp.route('/reports', methods=['GET'])
def get_reports():
    """Retorna todos os relatórios mensais"""
    try:
        reports = MonthlyReport.query.all()
        return jsonify({
            'success': True,
            'reports': [report.to_dict() for report in reports]
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@analytics_bp.route('/reports', methods=['POST'])
def create_report():
    """Cria um novo relatório mensal"""
    try:
        data = request.get_json()
        
        # Verificar se já existe relatório para o mês/ano
        existing_report = MonthlyReport.query.filter_by(
            user_id=data.get('user_id', 1),  # Default user_id = 1
            year=data['year'],
            month=data['month']
        ).first()
        
        if existing_report:
            return jsonify({
                'success': False,
                'error': 'Relatório já existe para este mês/ano'
            }), 400
        
        report = MonthlyReport(
            user_id=data.get('user_id', 1),
            year=data['year'],
            month=data['month']
        )
        
        db.session.add(report)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'report': report.to_dict()
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@analytics_bp.route('/reports/<int:report_id>/time-data', methods=['POST'])
def add_time_data():
    """Adiciona dados de tempo a um relatório"""
    try:
        data = request.get_json()
        report_id = data['report_id']
        
        # Limpar dados existentes
        TimeData.query.filter_by(report_id=report_id).delete()
        
        # Adicionar novos dados
        for item in data['time_data']:
            time_entry = TimeData(
                report_id=report_id,
                category=item['category'],
                hours=item['hours'],
                quantity=item.get('quantity')
            )
            db.session.add(time_entry)
        
        db.session.commit()
        
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@analytics_bp.route('/reports/<int:report_id>/financial-data', methods=['POST'])
def add_financial_data():
    """Adiciona dados financeiros a um relatório"""
    try:
        data = request.get_json()
        report_id = data['report_id']
        
        # Limpar dados existentes
        FinancialData.query.filter_by(report_id=report_id).delete()
        
        # Adicionar novos dados
        for item in data['financial_data']:
            financial_entry = FinancialData(
                report_id=report_id,
                type=item['type'],
                category=item['category'],
                amount=item['amount'],
                description=item.get('description')
            )
            db.session.add(financial_entry)
        
        db.session.commit()
        
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@analytics_bp.route('/upload-pdf', methods=['POST'])
def upload_pdf():
    """Upload e processamento de PDF do Mobills"""
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'Nenhum arquivo enviado'}), 400
        
        file = request.files['file']
        report_id = request.form.get('report_id')
        
        if file.filename == '':
            return jsonify({'success': False, 'error': 'Nenhum arquivo selecionado'}), 400
        
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            
            # Criar diretório de upload se não existir
            os.makedirs(UPLOAD_FOLDER, exist_ok=True)
            
            file_path = os.path.join(UPLOAD_FOLDER, filename)
            file.save(file_path)
            
            # Processar PDF
            pdf_data = data_processor.extract_pdf_data(file_path)
            
            if pdf_data['success']:
                # Salvar dados financeiros no banco
                if report_id:
                    # Limpar dados financeiros existentes
                    FinancialData.query.filter_by(report_id=report_id).delete()
                    
                    # Adicionar receitas
                    for receita in pdf_data['receitas']:
                        financial_entry = FinancialData(
                            report_id=report_id,
                            type='receita',
                            category=receita['category'],
                            amount=receita['amount'],
                            description=receita['description']
                        )
                        db.session.add(financial_entry)
                    
                    # Adicionar despesas
                    for despesa in pdf_data['despesas']:
                        financial_entry = FinancialData(
                            report_id=report_id,
                            type='despesa',
                            category=despesa['category'],
                            amount=despesa['amount'],
                            description=despesa['description']
                        )
                        db.session.add(financial_entry)
                    
                    # Registrar arquivo
                    uploaded_file = UploadedFile(
                        report_id=report_id,
                        file_type='mobills_pdf',
                        file_name=filename,
                        file_path=file_path,
                        file_size=os.path.getsize(file_path),
                        processed=True
                    )
                    db.session.add(uploaded_file)
                    
                    db.session.commit()
                
                return jsonify({
                    'success': True,
                    'data': pdf_data,
                    'message': 'PDF processado com sucesso'
                })
            else:
                return jsonify({
                    'success': False,
                    'error': pdf_data['error']
                }), 500
        
        return jsonify({'success': False, 'error': 'Tipo de arquivo não permitido'}), 400
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@analytics_bp.route('/reports/<int:report_id>/calculate-kpis', methods=['POST'])
def calculate_kpis(report_id):
    """Calcula KPIs para um relatório"""
    try:
        # Buscar dados do relatório
        time_data = TimeData.query.filter_by(report_id=report_id).all()
        financial_data = FinancialData.query.filter_by(report_id=report_id).all()
        
        # Converter para formato adequado
        time_data_dict = [td.to_dict() for td in time_data]
        financial_data_dict = [fd.to_dict() for fd in financial_data]
        
        # Calcular KPIs
        kpis = data_processor.calculate_kpis(time_data_dict, financial_data_dict)
        
        # Limpar KPIs existentes
        KPI.query.filter_by(report_id=report_id).delete()
        
        # Salvar novos KPIs
        for kpi_name, kpi_value in kpis.items():
            kpi_unit = None
            if 'percentual' in kpi_name or 'indice' in kpi_name:
                kpi_unit = '%'
            elif 'receita' in kpi_name or 'despesa' in kpi_name or 'saldo' in kpi_name or 'valor_hora' in kpi_name:
                kpi_unit = 'R$'
            elif 'horas' in kpi_name:
                kpi_unit = 'h'
            
            kpi_entry = KPI(
                report_id=report_id,
                kpi_name=kpi_name,
                kpi_value=kpi_value,
                kpi_unit=kpi_unit
            )
            db.session.add(kpi_entry)
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'kpis': kpis
        })
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

@analytics_bp.route('/reports/<int:report_id>/dashboard', methods=['GET'])
def get_dashboard_data(report_id):
    """Retorna dados formatados para o dashboard"""
    try:
        # Buscar dados do relatório
        time_data = TimeData.query.filter_by(report_id=report_id).all()
        financial_data = FinancialData.query.filter_by(report_id=report_id).all()
        kpis_data = KPI.query.filter_by(report_id=report_id).all()
        
        # Converter para formato adequado
        time_data_dict = [td.to_dict() for td in time_data]
        financial_data_dict = [fd.to_dict() for fd in financial_data]
        kpis_dict = {kpi.kpi_name: kpi.kpi_value for kpi in kpis_data}
        
        # Gerar dados do dashboard
        dashboard_data = data_processor.generate_dashboard_data(
            time_data_dict, 
            financial_data_dict, 
            kpis_dict
        )
        
        return jsonify({
            'success': True,
            'dashboard': dashboard_data
        })
    
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@analytics_bp.route('/reports/<int:report_id>', methods=['DELETE'])
def delete_report(report_id):
    """Deleta um relatório e todos os dados associados"""
    try:
        report = MonthlyReport.query.get_or_404(report_id)
        db.session.delete(report)
        db.session.commit()
        
        return jsonify({'success': True, 'message': 'Relatório deletado com sucesso'})
    
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)}), 500

