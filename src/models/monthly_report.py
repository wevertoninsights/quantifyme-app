from src.models.user import db
from datetime import datetime

class MonthlyReport(db.Model):
    __tablename__ = 'monthly_reports'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False)  # Removido foreign key temporariamente
    year = db.Column(db.Integer, nullable=False)
    month = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relacionamentos
    time_data = db.relationship('TimeData', backref='report', lazy=True, cascade='all, delete-orphan')
    financial_data = db.relationship('FinancialData', backref='report', lazy=True, cascade='all, delete-orphan')
    kpis = db.relationship('KPI', backref='report', lazy=True, cascade='all, delete-orphan')
    uploaded_files = db.relationship('UploadedFile', backref='report', lazy=True, cascade='all, delete-orphan')
    
    __table_args__ = (db.UniqueConstraint('user_id', 'year', 'month', name='unique_user_month'),)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'year': self.year,
            'month': self.month,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }

class TimeData(db.Model):
    __tablename__ = 'time_data'
    
    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey('monthly_reports.id'), nullable=False)
    category = db.Column(db.String(100), nullable=False)
    hours = db.Column(db.Float, nullable=False)
    quantity = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'report_id': self.report_id,
            'category': self.category,
            'hours': self.hours,
            'quantity': self.quantity,
            'created_at': self.created_at.isoformat()
        }

class FinancialData(db.Model):
    __tablename__ = 'financial_data'
    
    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey('monthly_reports.id'), nullable=False)
    type = db.Column(db.String(20), nullable=False)  # 'receita' ou 'despesa'
    category = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'report_id': self.report_id,
            'type': self.type,
            'category': self.category,
            'amount': self.amount,
            'description': self.description,
            'created_at': self.created_at.isoformat()
        }

class KPI(db.Model):
    __tablename__ = 'kpis'
    
    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey('monthly_reports.id'), nullable=False)
    kpi_name = db.Column(db.String(100), nullable=False)
    kpi_value = db.Column(db.Float, nullable=False)
    kpi_unit = db.Column(db.String(20))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'report_id': self.report_id,
            'kpi_name': self.kpi_name,
            'kpi_value': self.kpi_value,
            'kpi_unit': self.kpi_unit,
            'created_at': self.created_at.isoformat()
        }

class UploadedFile(db.Model):
    __tablename__ = 'uploaded_files'
    
    id = db.Column(db.Integer, primary_key=True)
    report_id = db.Column(db.Integer, db.ForeignKey('monthly_reports.id'), nullable=False)
    file_type = db.Column(db.String(50), nullable=False)  # 'calendar', 'mobills_pdf'
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size = db.Column(db.Integer)
    processed = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'report_id': self.report_id,
            'file_type': self.file_type,
            'file_name': self.file_name,
            'file_path': self.file_path,
            'file_size': self.file_size,
            'processed': self.processed,
            'created_at': self.created_at.isoformat()
        }

