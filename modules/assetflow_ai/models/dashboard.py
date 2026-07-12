# -*- coding: utf-8 -*-
from collections import Counter

from odoo import models, fields, api, _


class AssetFlowDashboard(models.TransientModel):
    _name = "assetflow.dashboard"
    _description = "AssetFlow Executive Dashboard"

    # ── KPI Summary ───────────────────────────────────────────────────────────
    total_assets = fields.Integer(string="Total Assets", compute="_compute_dashboard_stats")
    available_assets = fields.Integer(string="Available Assets", compute="_compute_dashboard_stats")
    allocated_assets = fields.Integer(string="Allocated Assets", compute="_compute_dashboard_stats")
    maintenance_assets = fields.Integer(string="Assets in Maintenance", compute="_compute_dashboard_stats")
    total_value = fields.Float(string="Total Asset Value", compute="_compute_dashboard_stats", digits=(16, 2))
    estimated_loss = fields.Float(string="Estimated Business Loss", compute="_compute_dashboard_stats", digits=(16, 2))
    ai_decisions_count = fields.Integer(string="Today's AI Decisions", compute="_compute_dashboard_stats")

    # ── Business Loss Breakdown ───────────────────────────────────────────────
    loss_idle_assets = fields.Float(string="Idle Asset Loss", compute="_compute_business_loss", digits=(16, 2))
    loss_unused_licenses = fields.Float(string="Unused License Loss", compute="_compute_business_loss", digits=(16, 2))
    loss_maintenance_delay = fields.Float(string="Maintenance Delay Loss", compute="_compute_business_loss", digits=(16, 2))
    loss_duplicate_purchases = fields.Float(string="Duplicate Purchase Loss", compute="_compute_business_loss", digits=(16, 2))
    potential_savings = fields.Float(string="Potential Savings", compute="_compute_business_loss", digits=(16, 2))

    # ── Today's AI Decisions Feed ─────────────────────────────────────────────
    today_decision_ids = fields.Many2many(
        'assetflow.ai.decision',
        string="Today's Decisions",
        compute="_compute_today_decisions"
    )

    # ── High-Risk AI Predictions ──────────────────────────────────────────────
    high_risk_prediction_ids = fields.Many2many(
        'assetflow.ai.prediction',
        string="High Risk Predictions",
        compute="_compute_high_risk_predictions"
    )

    def _compute_dashboard_stats(self):
        Asset = self.env['assetflow.asset']
        all_assets = Asset.search([])

        allocated = all_assets.filtered(lambda r: r.status == 'active' and r.location)
        available = all_assets.filtered(lambda r: r.status == 'active' and not r.location)
        maintenance = all_assets.filtered(lambda r: r.status == 'maintenance')
        total_val = sum(all_assets.mapped('value'))
        est_loss = sum(maintenance.mapped('value')) * 0.15

        today_start = fields.Datetime.to_string(
            fields.Datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        )
        decisions_count = self.env['assetflow.ai.decision'].search_count([
            ('create_date', '>=', today_start)
        ])

        for record in self:
            record.total_assets = len(all_assets)
            record.available_assets = len(available)
            record.allocated_assets = len(allocated)
            record.maintenance_assets = len(maintenance)
            record.total_value = total_val
            record.estimated_loss = est_loss
            record.ai_decisions_count = decisions_count

    def _compute_business_loss(self):
        Asset = self.env['assetflow.asset']
        all_assets = Asset.search([])

        # Idle Assets: Active with no location — 10% opportunity cost
        idle = all_assets.filtered(lambda r: r.status == 'active' and not r.location)
        loss_idle = sum(idle.mapped('value')) * 0.10

        # Unused Licenses: Software category with utilization below 20%
        unused_licenses = all_assets.filtered(
            lambda r: r.category and r.category.lower() == 'software'
            and r.status == 'active'
            and r.utilization < 20.0
        )
        loss_licenses = sum(
            a.value * ((20.0 - a.utilization) / 100.0) for a in unused_licenses
        )

        # Maintenance Delay: 12% of maintenance asset value
        in_maintenance = all_assets.filtered(lambda r: r.status == 'maintenance')
        loss_maint = sum(in_maintenance.mapped('value')) * 0.12

        # Duplicate Purchases: 8% of value across duplicated categories
        category_counts = Counter(a.category for a in all_assets if a.category)
        duplicated_categories = {cat for cat, cnt in category_counts.items() if cnt > 1}
        duplicate_assets = all_assets.filtered(lambda r: r.category in duplicated_categories)
        loss_dupes = sum(duplicate_assets.mapped('value')) * 0.08

        savings = loss_idle + loss_licenses + loss_maint + loss_dupes

        for record in self:
            record.loss_idle_assets = loss_idle
            record.loss_unused_licenses = loss_licenses
            record.loss_maintenance_delay = loss_maint
            record.loss_duplicate_purchases = loss_dupes
            record.potential_savings = savings

    def _compute_today_decisions(self):
        today_start = fields.Datetime.to_string(
            fields.Datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        )
        decisions = self.env['assetflow.ai.decision'].search([
            ('create_date', '>=', today_start)
        ], order='priority desc, id desc')

        for record in self:
            record.today_decision_ids = decisions

    def _compute_high_risk_predictions(self):
        predictions = self.env['assetflow.ai.prediction'].search([
            ('risk_category', 'in', ['high', 'critical'])
        ], order='failure_probability desc, id desc')

        for record in self:
            record.high_risk_prediction_ids = predictions

    def action_refresh(self):
        return {
            'type': 'ir.actions.client',
            'tag': 'reload',
        }


class AssetFlowAIDecision(models.Model):
    _name = "assetflow.ai.decision"
    _description = "AssetFlow AI Decision Log"
    _order = "priority desc, id desc"

    name = fields.Char(
        string="Decision Title",
        required=True,
        help="Short title describing the AI decision (e.g. Replace Laptop A)."
    )
    asset_id = fields.Many2one('assetflow.asset', string="Asset", required=True)
    decision_type = fields.Selection([
        ('replace', 'Replace'),
        ('maintenance', 'Schedule Maintenance'),
        ('retire', 'Retire Asset'),
        ('optimize', 'Optimize Location'),
        ('keep', 'Keep Asset')
    ], string="Decision Type", required=True)
    reason = fields.Text(string="Trigger / Reasoning", required=True)
    expected_saving = fields.Float(string="Expected Saving", default=0.0, digits=(16, 2))
    confidence = fields.Float(string="Confidence Score (%)")
    priority = fields.Selection([
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical')
    ], string="Priority", default='medium', required=True)
    execution_status = fields.Selection([
        ('pending', 'Pending'),
        ('executed', 'Executed'),
        ('rejected', 'Rejected')
    ], string="Status", default='pending', required=True)
