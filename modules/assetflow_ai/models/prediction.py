# -*- coding: utf-8 -*-
from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class AssetFlowAIPrediction(models.Model):
    _name = "assetflow.ai.prediction"
    _description = "AssetFlow AI Failure Prediction"
    _order = "failure_probability desc, id desc"

    asset_id = fields.Many2one(
        'assetflow.asset',
        string="Asset",
        required=True,
        ondelete='cascade',
        index=True
    )
    failure_probability = fields.Float(
        string="Failure Probability (%)",
        required=True,
        default=0.0,
        help="AI-computed probability (0–100%) that this asset will fail within the predicted window."
    )
    predicted_failure_days = fields.Integer(
        string="Predicted Failure Window (Days)",
        required=True,
        default=30,
        help="Number of days within which failure is predicted."
    )
    prediction_date = fields.Date(
        string="Prediction Date",
        default=fields.Date.context_today,
        required=True
    )
    risk_category = fields.Selection([
        ('low', 'Low Risk'),
        ('medium', 'Medium Risk'),
        ('high', 'High Risk'),
        ('critical', 'Critical Risk')
    ], string="Risk Category", compute="_compute_risk_category", store=True)

    notes = fields.Text(string="Prediction Notes")

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        required=True,
        default=lambda self: self.env.company
    )

    @api.depends('failure_probability')
    def _compute_risk_category(self):
        for record in self:
            p = record.failure_probability
            if p >= 80:
                record.risk_category = 'critical'
            elif p >= 60:
                record.risk_category = 'high'
            elif p >= 40:
                record.risk_category = 'medium'
            else:
                record.risk_category = 'low'

    @api.constrains('failure_probability')
    def _check_probability_range(self):
        for record in self:
            if not (0.0 <= record.failure_probability <= 100.0):
                raise ValidationError(_("Failure probability must be between 0% and 100%."))

    @api.constrains('predicted_failure_days')
    def _check_failure_days(self):
        for record in self:
            if record.predicted_failure_days < 1:
                raise ValidationError(_("Predicted failure window must be at least 1 day."))
