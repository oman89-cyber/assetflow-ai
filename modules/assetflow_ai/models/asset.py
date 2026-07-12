# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class AssetFlowAsset(models.Model):
    _name = "assetflow.asset"
    _description = "Enterprise Asset"
    _order = "asset_id desc, id desc"

    name = fields.Char(string="Asset Name", required=True)
    asset_id = fields.Char(
        string="Asset ID",
        required=True,
        copy=False,
        readonly=True,
        index=True,
        default=lambda self: _("New")
    )
    category = fields.Char(string="Category")
    location = fields.Char(string="Location")
    value = fields.Float(string="Asset Value", required=True, default=0.0)
    
    status = fields.Selection([
        ('active', 'Active'),
        ('maintenance', 'Maintenance'),
        ('retired', 'Retired')
    ], string="Status", default='active', required=True, copy=False)
    
    serial_number = fields.Char(string="Serial/License Number")
    purchase_date = fields.Date(string="Purchase Date", default=fields.Date.context_today)
    warranty_date = fields.Date(string="Warranty Expiry Date")
    description = fields.Text(string="Description")
    
    company_id = fields.Many2one(
        'res.company', 
        string='Company', 
        required=True, 
        default=lambda self: self.env.company
    )
    
    active = fields.Boolean(default=True)

    # ── AI Intelligence Fields ────────────────────────────────────────────────
    health_score = fields.Float(
        string="Health Score (%)",
        default=100.0,
        help="AI-computed asset health percentage (0–100)."
    )
    risk_level = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical')
    ], string="Risk Level", default='low')
    utilization = fields.Float(
        string="Utilization (%)",
        default=0.0,
        help="Percentage of time the asset is actively being used."
    )
    business_value = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical')
    ], string="Business Value", default='medium')
    ai_recommendation = fields.Selection([
        ('keep', 'Keep'),
        ('maintain', 'Schedule Maintenance'),
        ('retire', 'Retire'),
        ('replace', 'Replace'),
        ('optimize', 'Optimize')
    ], string="AI Recommendation", default='keep')

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('asset_id', _('New')) == _('New'):
                vals['asset_id'] = self.env['ir.sequence'].next_by_code('assetflow.asset') or _('New')
        return super().create(vals_list)

    def action_activate(self):
        for record in self:
            record.status = 'active'

    def action_maintenance(self):
        for record in self:
            record.status = 'maintenance'

    def action_retire(self):
        for record in self:
            record.status = 'retired'
