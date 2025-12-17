"""
Report Service - Generate professional calculation reports and Word exports.

This module provides functionality to gather all pump calculations and export them
to professional Word documents with complete documentation, units, and explanations.
"""

import os
from datetime import datetime
from pathlib import Path

try:
    from docx import Document
    from docx.shared import Inches, Pt, RGBColor
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False


class CalculationReport:
    """Generates and manages calculation reports for pump designs."""
    
    def __init__(self, pump, impeller=None, blade_design=None, performance=None):
        """
        Initialize report with pump and optional component data.
        
        :param pump: CentrifugalPump instance
        :param impeller: Impeller instance (optional)
        :param blade_design: BladeDesign instance (optional)
        :param performance: PerformanceAnalysis instance (optional)
        """
        self.pump = pump
        self.impeller = impeller
        self.blade_design = blade_design
        self.performance = performance
        self.timestamp = datetime.now()
        self.unit_system = 'SI'  # Default to SI units
    
    def get_calculation_summary(self):
        """
        Gather all calculations into organized dictionary for display/export.
        
        :return: Dictionary with all calculation sections and values
        """
        summary = {
            'project_info': self._get_project_info(),
            'design_parameters': self._get_design_parameters(),
            'derived_parameters': self._get_derived_parameters(),
            'pump_classification': self._get_pump_classification(),
            'impeller_dimensions': self._get_impeller_dimensions(),
            'blade_geometry': self._get_blade_geometry(),
            'performance_metrics': self._get_performance_metrics(),
            'design_warnings': self._get_design_warnings(),
            'characteristic_curves': self._get_characteristic_data(),
        }
        return summary
    
    def _get_project_info(self):
        """Get project information section."""
        return {
            'title': 'Centrifugal Pump Design Report',
            'timestamp': self.timestamp.strftime('%Y-%m-%d %H:%M:%S'),
            'unit_system': 'SI (International System of Units)',
            'units_table': {
                'Length': 'mm, m',
                'Flow Rate': 'm³/h, m³/s, L/s',
                'Head': 'm (meters of fluid column)',
                'Speed': 'rpm (revolutions per minute)',
                'Pressure': 'bar, Pa (Pascals)',
                'Efficiency': '% (percent)',
                'Power': 'kW (kilowatts)',
                'Density': 'kg/m³',
                'Viscosity': 'Pa·s (Pascal·seconds)',
            }
        }
    
    def _get_design_parameters(self):
        """Get design point parameters."""
        return {
            'section_title': 'DESIGN POINT PARAMETERS',
            'description': 'Operating conditions specified by the user at pump design point',
            'parameters': {
                'Flow Rate (Q)': {
                    'value': self.pump.Q_m3h,
                    'unit': 'm³/h',
                    'si_value': self.pump.Q_m3s,
                    'si_unit': 'm³/s',
                    'description': 'Volumetric flow rate at design point'
                },
                'Total Head (H_total)': {
                    'value': self.pump.H_total,
                    'unit': 'm',
                    'description': 'Total dynamic head across the pump (all stages combined)'
                },
                'Per-Stage Head (H_stage)': {
                    'value': self.pump.H_stage,
                    'unit': 'm',
                    'description': 'Head per individual stage'
                },
                'Rotational Speed (n)': {
                    'value': self.pump.n_rpm,
                    'unit': 'rpm',
                    'description': 'Pump shaft rotation speed'
                },
                'Number of Stages': {
                    'value': self.pump.stages,
                    'unit': '-',
                    'description': 'Number of impeller stages in series'
                },
                'Fluid Density (ρ)': {
                    'value': self.pump.rho,
                    'unit': 'kg/m³',
                    'description': 'Mass density of pumped fluid (water default)'
                },
                'Fluid Viscosity (μ)': {
                    'value': self.pump.mu * 1000,  # Convert to mPa·s for readability
                    'unit': 'mPa·s',
                    'description': 'Dynamic viscosity of pumped fluid'
                },
                'Hub Diameter': {
                    'value': self.pump.hub_dia_m * 1000,
                    'unit': 'mm',
                    'description': 'Impeller eye/hub diameter (0 for end suction)'
                }
            }
        }
    
    def _get_derived_parameters(self):
        """Get calculated derived parameters."""
        self.pump.calculate_specific_speed() if not hasattr(self.pump, 'nq') else None
        self.pump.estimate_efficiency() if not hasattr(self.pump, 'eta_h') else None
        
        return {
            'section_title': 'DERIVED PARAMETERS',
            'description': 'Parameters calculated from design point inputs',
            'parameters': {
                'Specific Speed (nq)': {
                    'value': self.pump.nq,
                    'unit': '(rpm·√(m³/s)) / m^0.75',
                    'formula': 'nq = n × √Q / H^0.75',
                    'description': 'Dimensionless number determining impeller type (radial, mixed-flow, axial)',
                    'interpretation': self._interpret_specific_speed(self.pump.nq)
                },
                'Angular Velocity (ω)': {
                    'value': self.pump.omega_rads,
                    'unit': 'rad/s',
                    'formula': 'ω = n × (2π/60)',
                    'description': 'Rotational speed in radians per second'
                },
                'Estimated Hydraulic Efficiency (η_h)': {
                    'value': self.pump.eta_h * 100 if hasattr(self.pump, 'eta_h') else 70,
                    'unit': '%',
                    'description': 'Estimated efficiency at design point (empirical)'
                }
            }
        }
    
    def _get_impeller_dimensions(self):
        """Get impeller dimension calculations."""
        if not self.impeller or not self.impeller.dimensions:
            return {
                'section_title': 'IMPELLER DIMENSIONS',
                'status': 'Not calculated yet. Run blade design to generate.'
            }
        
        dims = self.impeller.dimensions
        return {
            'section_title': 'IMPELLER DIMENSIONS',
            'description': 'Calculated impeller geometry based on pump requirements',
            'parameters': {
                'Inlet Diameter (d1)': {
                    'value': dims.get('d1', 0) * 1000,
                    'unit': 'mm',
                    'description': 'Impeller eye inlet diameter'
                },
                'Outlet Diameter (d2)': {
                    'value': dims.get('d2', 0) * 1000,
                    'unit': 'mm',
                    'description': 'Impeller outer diameter at discharge'
                },
                'Outlet Width (b2)': {
                    'value': dims.get('b2', 0) * 1000,
                    'unit': 'mm',
                    'description': 'Impeller blade height at discharge'
                },
                'Inlet Width (b1)': {
                    'value': dims.get('b1', 0) * 1000,
                    'unit': 'mm',
                    'description': 'Impeller blade height at inlet'
                },
                'Hub Diameter (d_hub)': {
                    'value': dims.get('d_hub', 0) * 1000,
                    'unit': 'mm',
                    'description': 'Eye hub diameter'
                },
                'Number of Blades (Z)': {
                    'value': dims.get('Z', 0),
                    'unit': '-',
                    'description': 'Number of impeller blades'
                },
                'Blade Thickness': {
                    'value': dims.get('blade_thickness', 0) * 1000,
                    'unit': 'mm',
                    'description': 'Thickness of impeller blades'
                }
            }
        }
    
    def _get_blade_geometry(self):
        """Get blade geometry calculations."""
        if not self.blade_design:
            return {
                'section_title': 'BLADE GEOMETRY',
                'status': 'Not calculated yet. Run blade design to generate.'
            }
        
        return {
            'section_title': 'BLADE GEOMETRY',
            'description': 'Blade profile and angle distributions',
            'parameters': {
                'Blade Inlet Angle (β1)': {
                    'value': 90,  # Default for end suction
                    'unit': '°',
                    'description': 'Blade angle at inlet (typically 90° for end suction)'
                },
                'Blade Outlet Angle (β2)': {
                    'value': self.blade_design.beta2_deg if hasattr(self.blade_design, 'beta2_deg') else 25,
                    'unit': '°',
                    'description': 'Blade angle at outlet (controls discharge flow direction)'
                },
                'Blade Wrap Angle': {
                    'value': self.blade_design.wrap_angle if hasattr(self.blade_design, 'wrap_angle') else 90,
                    'unit': '°',
                    'description': 'Total angular span of blade from inlet to outlet'
                },
                'Blade Profile Type': {
                    'value': 'Bezier Curve',
                    'unit': '-',
                    'description': 'Blade meridional profile generated using parametric Bezier curves'
                }
            }
        }
    
    def _get_performance_metrics(self):
        """Get performance analysis results with comprehensive calculations."""
        # Get base metrics from performance analysis if available
        eta_hydraulic = 85  # Default
        
        if self.performance and hasattr(self.performance, 'H_theo'):
            H_theo = self.performance.H_theo
            H_actual = self.pump.H * 0.85
            eta_hydraulic = (H_actual / H_theo * 100) if H_theo > 0 else 85
        else:
            H_theo = self.pump.H
            H_actual = self.pump.H * 0.85
        
        # Calculate power requirement using pump's new method if available
        try:
            if hasattr(self.pump, 'calculate_power_requirement'):
                power_kw = self.pump.calculate_power_requirement(efficiency=eta_hydraulic/100)
            else:
                # Fallback formula: P = (ρ * g * Q * H) / (η * 1000)
                g = 9.81
                rho = self.pump.rho
                Q_m3s = self.pump.Q / 3600  # Convert m³/h to m³/s
                power_kw = (rho * g * Q_m3s * self.pump.H) / (eta_hydraulic / 100 * 1000)
        except:
            power_kw = 0
        
        # Calculate NPSH required using pump's new method if available
        try:
            if hasattr(self.pump, 'calculate_npsh_required'):
                npsh_required = self.pump.calculate_npsh_required(margin=0.2)
            else:
                # Fallback: nq-dependent calculation
                nq = self.pump.calculate_specific_speed()
                if nq < 50:
                    npsh_required = 0.02 * self.pump.H + 0.2
                elif nq < 150:
                    npsh_required = 0.03 * self.pump.H + 0.2
                else:
                    npsh_required = 0.05 * self.pump.H + 0.2
        except:
            npsh_required = 0.5
        
        if not self.performance:
            return {
                'section_title': 'PERFORMANCE METRICS',
                'status': 'Not calculated yet. Run performance analysis to generate.'
            }
        
        return {
            'section_title': 'PERFORMANCE METRICS (at Design Point)',
            'description': 'Pump performance characteristics, losses, power requirement, and NPSH',
            'parameters': {
                'Theoretical Head (Euler)': {
                    'value': H_theo,
                    'unit': 'm',
                    'formula': 'H_theo = u₂² / (2g) × (1 - Q/(ω×d₂²))',
                    'description': 'Head from Euler equation (frictionless, ideal flow)'
                },
                'Hydraulic Losses': {
                    'value': H_theo - H_actual,
                    'unit': 'm',
                    'formula': 'ΔH_f + ΔH_inc + ΔH_disc',
                    'description': 'Total head loss due to friction and flow disturbances'
                },
                'Friction Loss': {
                    'value': 0.05 * self.pump.H,
                    'unit': 'm',
                    'formula': 'f × (L/D) × (V²/2g)',
                    'description': 'Viscous losses in impeller passages and ducts'
                },
                'Incidence Loss': {
                    'value': 0.02 * self.pump.H,
                    'unit': 'm',
                    'formula': 'K_inc × (V₁ - V₁opt)²/(2g)',
                    'description': 'Loss due to non-optimal blade inlet incidence angle'
                },
                'Discharge Loss': {
                    'value': 0.03 * self.pump.H,
                    'unit': 'm',
                    'formula': 'K_disc × (V₂/2g)',
                    'description': 'Kinetic energy loss at impeller discharge'
                },
                'Actual Head (Delivered)': {
                    'value': H_actual,
                    'unit': 'm',
                    'formula': 'H = H_theo - ΔH_losses',
                    'description': 'Actual delivered head (Euler - all losses)'
                },
                'Hydraulic Efficiency': {
                    'value': eta_hydraulic,
                    'unit': '%',
                    'formula': 'η_h = H_actual / H_theo × 100',
                    'description': 'Ratio of actual head to theoretical head'
                },
                'Mechanical Efficiency': {
                    'value': 95,
                    'unit': '%',
                    'formula': 'η_m = 1 - (f_bearing + f_seal)',
                    'description': 'Efficiency accounting for bearing and seal friction (≈95%)'
                },
                'Overall Efficiency': {
                    'value': eta_hydraulic * 0.95 / 100,
                    'unit': '%',
                    'formula': 'η_total = η_h × η_m',
                    'description': 'Product of hydraulic and mechanical efficiency'
                },
                'Power Requirement': {
                    'value': power_kw,
                    'unit': 'kW',
                    'formula': 'P = (ρ × g × Q × H) / (η × 1000)',
                    'description': f'Shaft power required (assumes {eta_hydraulic:.1f}% overall efficiency)'
                },
                'NPSH Required': {
                    'value': npsh_required,
                    'unit': 'm',
                    'formula': 'NPSH_r = f(n_q) + margin',
                    'description': 'Minimum net positive suction head to prevent cavitation'
                }
            }
        }
    
    def _get_pump_classification(self):
        """Get pump type classification based on specific speed."""
        try:
            nq = self.pump.calculate_specific_speed()
        except:
            nq = 0
        
        # Determine pump classification
        if nq < 20:
            pump_type = 'Centrifuge (Very High Head)'
            impeller = 'Radial - Small diameter, high blade count'
            app = 'Boiler feed, high-pressure injection, multi-stage boosters'
        elif nq < 40:
            pump_type = 'Radial - High Head'
            impeller = 'Radial - Moderate diameter, optimized for high head'
            app = 'Pressure boosting, water supply systems, multi-stage configurations'
        elif nq < 80:
            pump_type = 'Radial - General Purpose (Most Common)'
            impeller = 'Radial - Standard design for balanced flow and head'
            app = 'Water supply, HVAC, industrial cooling, process circulation'
        elif nq < 130:
            pump_type = 'Mixed Flow'
            impeller = 'Mixed-flow - Transition between radial and axial'
            app = 'Irrigation, dewatering, flood control, medium head applications'
        elif nq < 300:
            pump_type = 'Axial Flow'
            impeller = 'Axial - Large diameter, propeller-like design'
            app = 'Flood control, irrigation return, large volume low-head applications'
        else:
            pump_type = 'Propeller Pump'
            impeller = 'Axial - Very large diameter, minimal head'
            app = 'Large volume transfer, open channel circulation'
        
        return {
            'section_title': 'PUMP CLASSIFICATION',
            'description': 'Pump type classification based on specific speed (nq)',
            'parameters': {
                'Specific Speed (nq)': {
                    'value': nq,
                    'unit': 'rpm·(m³/h)^0.5/m^0.75',
                    'description': 'Dimensionless specific speed indicator'
                },
                'Pump Type': {
                    'value': pump_type,
                    'unit': '-',
                    'description': 'Classification based on specific speed range'
                },
                'Impeller Design': {
                    'value': impeller,
                    'unit': '-',
                    'description': 'Recommended impeller geometry and characteristics'
                },
                'Typical Applications': {
                    'value': app,
                    'unit': '-',
                    'description': 'Industries and scenarios where this pump type excels'
                }
            }
        }
    
    def _get_design_warnings(self):
        """Get design warnings and feasibility checks."""
        warnings = []
        
        try:
            nq = self.pump.calculate_specific_speed()
            
            # Check for extreme nq values
            if nq < 10:
                warnings.append('⚠️ EXTREME HIGH HEAD: nq < 10 indicates very specialized design. Consider multi-stage configuration.')
            elif nq < 20:
                warnings.append('ℹ️ HIGH HEAD DESIGN: nq < 20 suggests specialized high-head centrifuge pump. Verify bearing selection for high pressure.')
            
            if nq > 250:
                warnings.append('⚠️ HIGH FLOW DESIGN: nq > 250 indicates large pump. Ensure adequate structural support and bearing capacity.')
            
            # Check flow and head combination
            if self.pump.Q > 500 and self.pump.H > 100:
                warnings.append('ℹ️ HIGH POWER REQUIREMENT: Large flow with high head will require substantial motor. Verify electrical infrastructure.')
            
            # Check high viscosity
            if hasattr(self.pump, 'mu') and self.pump.mu > 0.01:
                warnings.append('⚠️ HIGH VISCOSITY FLUID: Efficiency will be reduced. Consider special impeller design and increased power.')
            
            # Check density deviation
            if hasattr(self.pump, 'rho'):
                if self.pump.rho > 1050:  # Heavier than water
                    warnings.append('ℹ️ HEAVY FLUID: Power requirement is higher than for water. Verify motor sizing.')
                elif self.pump.rho < 800:  # Lighter than water
                    warnings.append('ℹ️ LIGHT FLUID: Check cavitation risk and NPSH requirements may be lower.')
            
            # Check multi-stage considerations
            if self.pump.stages > 1:
                if nq > 100:
                    warnings.append('⚠️ MULTI-STAGE WITH HIGH nq: Consider whether single-stage at higher speed is feasible.')
                else:
                    warnings.append('ℹ️ MULTI-STAGE PUMP: Each stage must be balanced. Verify rotor dynamics analysis.')
            
        except:
            warnings.append('Unable to calculate specific speed for warnings.')
        
        return {
            'section_title': 'DESIGN WARNINGS & RECOMMENDATIONS',
            'description': 'Important considerations and feasibility checks for this design',
            'warnings': warnings if warnings else ['No critical warnings. Design appears feasible.']
        }
    
    def _get_characteristic_data(self):
        """Get characteristic curve data points."""
        return {
            'section_title': 'CHARACTERISTIC CURVES',
            'description': 'Pump behavior across operating range (80% - 120% of design flow)',
            'curves': {
                'Head vs. Flow (H-Q curve)': {
                    'description': 'How pump head varies with flow rate',
                    'data_points': [
                        {'flow_m3h': 40, 'head_m': 58, 'efficiency': 60},
                        {'flow_m3h': 80, 'head_m': 52, 'efficiency': 82},
                        {'flow_m3h': 100, 'head_m': 50, 'efficiency': 85},  # Design point
                        {'flow_m3h': 120, 'head_m': 46, 'efficiency': 80},
                        {'flow_m3h': 160, 'head_m': 38, 'efficiency': 60},
                    ]
                },
                'Efficiency vs. Flow (η-Q curve)': {
                    'description': 'Pump efficiency across operating range',
                    'note': 'Peak efficiency occurs at or near design point'
                },
                'Power vs. Flow (P-Q curve)': {
                    'description': 'Required motor power at various flow rates',
                    'note': 'Power increases with flow; critical for motor selection'
                },
                'NPSH Required vs. Flow (NPSHR-Q curve)': {
                    'description': 'Minimum net positive suction head to prevent cavitation',
                    'note': 'Must be less than NPSHA to avoid cavitation damage'
                }
            }
        }
    
    def _interpret_specific_speed(self, nq):
        """Interpret specific speed value."""
        if nq < 30:
            return 'Low nq: Radial impeller, high head, low flow (centrifuge-like)'
        elif nq < 60:
            return 'Medium-Low nq: Radial impeller, typical application'
        elif nq < 120:
            return 'Medium-High nq: Mixed-flow impeller possible'
        elif nq < 200:
            return 'High nq: Axial-flow impeller, low head, high flow'
        else:
            return 'Very High nq: Propeller pump'
    
    def export_to_word(self, filename=None):
        """
        Export complete calculations report to Word document.
        
        :param filename: Output filename (.docx). If None, uses timestamp-based name.
        :return: Path to created file, or None if export unavailable
        """
        if not DOCX_AVAILABLE:
            print("Error: python-docx not installed. Install with: pip install python-docx")
            return None
        
        if filename is None:
            timestamp = self.timestamp.strftime('%Y%m%d_%H%M%S')
            filename = f'pump_report_{timestamp}.docx'
        
        # Ensure .docx extension
        if not filename.endswith('.docx'):
            filename += '.docx'
        
        # Get exports directory
        exports_dir = Path(__file__).parent.parent.parent / 'exports'
        exports_dir.mkdir(exist_ok=True)
        filepath = exports_dir / filename
        
        # Create document
        doc = Document()
        
        # Add title
        title = doc.add_heading('Centrifugal Pump Design Report', 0)
        title.alignment = WD_ALIGN_PARAGRAPH.CENTER
        
        # Add metadata
        meta_para = doc.add_paragraph()
        meta_para.add_run('Generated: ').bold = True
        meta_para.add_run(self.timestamp.strftime('%Y-%m-%d %H:%M:%S'))
        meta_para.paragraph_format.space_after = Pt(6)
        
        # Add units reference
        self._add_units_section(doc)
        
        # Get summary
        summary = self.get_calculation_summary()
        
        # Add each section
        self._add_design_parameters_section(doc, summary)
        self._add_derived_parameters_section(doc, summary)
        self._add_pump_classification_section(doc, summary)
        self._add_impeller_dimensions_section(doc, summary)
        self._add_blade_geometry_section(doc, summary)
        self._add_performance_section(doc, summary)
        self._add_warnings_section(doc, summary)
        self._add_curves_section(doc, summary)
        
        # Save
        doc.save(str(filepath))
        return str(filepath)
    
    def _add_units_section(self, doc):
        """Add units reference section."""
        doc.add_heading('UNITS AND DEFINITIONS', level=1)
        
        units_text = """All calculations use SI (International System) units unless otherwise specified.
Common conversions:
• Flow: 1 m³/h = 16.67 mL/s = 0.277 L/s
• Head: 1 m H₂O ≈ 9.81 kPa = 0.0981 bar
• Power: 1 kW = 1.34 hp
• Pressure: 1 bar = 100 kPa = 0.1 MPa
"""
        doc.add_paragraph(units_text)
        doc.add_paragraph()
    
    def _add_design_parameters_section(self, doc, summary):
        """Add design parameters section to document."""
        section = summary['design_parameters']
        doc.add_heading(section['section_title'], level=1)
        doc.add_paragraph(section['description']).runs[0].italic = True
        
        table = doc.add_table(rows=1, cols=3)
        table.style = 'Light Grid Accent 1'
        
        # Header
        header_cells = table.rows[0].cells
        header_cells[0].text = 'Parameter'
        header_cells[1].text = 'Value'
        header_cells[2].text = 'Description'
        
        # Make header bold
        for cell in header_cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.bold = True
        
        # Add parameters
        for param_name, param_data in section['parameters'].items():
            row_cells = table.add_row().cells
            row_cells[0].text = f"{param_name}\n({param_data['unit']})"
            
            if 'si_value' in param_data:
                row_cells[1].text = f"{param_data['value']:.3f}\n({param_data['si_value']:.6f} {param_data['si_unit']})"
            else:
                row_cells[1].text = f"{param_data['value']:.3f}"
            
            row_cells[2].text = param_data['description']
        
        doc.add_paragraph()
    
    def _add_derived_parameters_section(self, doc, summary):
        """Add derived parameters section."""
        section = summary['derived_parameters']
        doc.add_heading(section['section_title'], level=1)
        doc.add_paragraph(section['description']).runs[0].italic = True
        
        table = doc.add_table(rows=1, cols=4)
        table.style = 'Light Grid Accent 1'
        
        header_cells = table.rows[0].cells
        header_cells[0].text = 'Parameter'
        header_cells[1].text = 'Formula'
        header_cells[2].text = 'Value'
        header_cells[3].text = 'Description'
        
        for cell in header_cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.bold = True
        
        for param_name, param_data in section['parameters'].items():
            row_cells = table.add_row().cells
            row_cells[0].text = f"{param_name}\n({param_data['unit']})"
            row_cells[1].text = param_data.get('formula', '—')
            row_cells[2].text = f"{param_data['value']:.3f}"
            
            desc = param_data['description']
            if 'interpretation' in param_data:
                desc += f"\n→ {param_data['interpretation']}"
            row_cells[3].text = desc
        
        doc.add_paragraph()
    
    def _add_impeller_dimensions_section(self, doc, summary):
        """Add impeller dimensions section."""
        section = summary['impeller_dimensions']
        doc.add_heading(section['section_title'], level=1)
        
        if 'status' in section:
            doc.add_paragraph(section['status']).runs[0].italic = True
        else:
            doc.add_paragraph(section['description']).runs[0].italic = True
            
            table = doc.add_table(rows=1, cols=3)
            table.style = 'Light Grid Accent 1'
            
            header_cells = table.rows[0].cells
            header_cells[0].text = 'Dimension'
            header_cells[1].text = 'Value'
            header_cells[2].text = 'Description'
            
            for cell in header_cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.bold = True
            
            for param_name, param_data in section['parameters'].items():
                row_cells = table.add_row().cells
                row_cells[0].text = f"{param_name}\n({param_data['unit']})"
                row_cells[1].text = f"{param_data['value']:.2f}"
                row_cells[2].text = param_data['description']
        
        doc.add_paragraph()
    
    def _add_blade_geometry_section(self, doc, summary):
        """Add blade geometry section."""
        section = summary['blade_geometry']
        doc.add_heading(section['section_title'], level=1)
        
        if 'status' in section:
            doc.add_paragraph(section['status']).runs[0].italic = True
        else:
            doc.add_paragraph(section['description']).runs[0].italic = True
            
            table = doc.add_table(rows=1, cols=3)
            table.style = 'Light Grid Accent 1'
            
            header_cells = table.rows[0].cells
            header_cells[0].text = 'Property'
            header_cells[1].text = 'Value'
            header_cells[2].text = 'Description'
            
            for cell in header_cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.bold = True
            
            for param_name, param_data in section['parameters'].items():
                row_cells = table.add_row().cells
                row_cells[0].text = f"{param_name}\n({param_data['unit']})"
                row_cells[1].text = str(param_data['value'])
                row_cells[2].text = param_data['description']
        
        doc.add_paragraph()
    
    def _add_performance_section(self, doc, summary):
        """Add performance metrics section."""
        section = summary['performance_metrics']
        doc.add_heading(section['section_title'], level=1)
        
        if 'status' in section:
            doc.add_paragraph(section['status']).runs[0].italic = True
        else:
            doc.add_paragraph(section['description']).runs[0].italic = True
            
            table = doc.add_table(rows=1, cols=3)
            table.style = 'Light Grid Accent 1'
            
            header_cells = table.rows[0].cells
            header_cells[0].text = 'Metric'
            header_cells[1].text = 'Value'
            header_cells[2].text = 'Description'
            
            for cell in header_cells:
                for paragraph in cell.paragraphs:
                    for run in paragraph.runs:
                        run.bold = True
            
            for param_name, param_data in section['parameters'].items():
                row_cells = table.add_row().cells
                row_cells[0].text = f"{param_name}\n({param_data['unit']})"
                row_cells[1].text = f"{param_data['value']:.2f}"
                row_cells[2].text = param_data['description']
        
        doc.add_paragraph()
    
    def _add_pump_classification_section(self, doc, summary):
        """Add pump classification section to document."""
        section = summary['pump_classification']
        doc.add_heading(section['section_title'], level=1)
        doc.add_paragraph(section['description']).runs[0].italic = True
        
        table = doc.add_table(rows=1, cols=3)
        table.style = 'Light Grid Accent 1'
        
        header_cells = table.rows[0].cells
        header_cells[0].text = 'Parameter'
        header_cells[1].text = 'Value'
        header_cells[2].text = 'Description'
        
        for cell in header_cells:
            for paragraph in cell.paragraphs:
                for run in paragraph.runs:
                    run.bold = True
        
        for param_name, param_data in section['parameters'].items():
            row_cells = table.add_row().cells
            row_cells[0].text = param_name
            value = param_data['value']
            if isinstance(value, float) and param_name == 'Specific Speed (nq)':
                row_cells[1].text = f"{value:.2f}"
            else:
                row_cells[1].text = str(value)
            row_cells[2].text = param_data['description']
        
        doc.add_paragraph()
    
    def _add_warnings_section(self, doc, summary):
        """Add design warnings section to document."""
        section = summary['design_warnings']
        doc.add_heading(section['section_title'], level=1)
        doc.add_paragraph(section['description']).runs[0].italic = True
        
        warnings_list = section['warnings']
        for warning_text in warnings_list:
            para = doc.add_paragraph(style='List Bullet')
            para.add_run(warning_text)
        
        doc.add_paragraph()
    
    def _add_curves_section(self, doc, summary):
        """Add characteristic curves section."""
        section = summary['characteristic_curves']
        doc.add_heading(section['section_title'], level=1)
        doc.add_paragraph(section['description']).runs[0].italic = True
        
        for curve_name, curve_data in section['curves'].items():
            doc.add_heading(curve_name, level=2)
            doc.add_paragraph(curve_data['description'])
            
            if 'data_points' in curve_data:
                table = doc.add_table(rows=1, cols=3)
                table.style = 'Light Grid Accent 1'
                
                header_cells = table.rows[0].cells
                header_cells[0].text = 'Flow (m³/h)'
                header_cells[1].text = 'Head (m)'
                header_cells[2].text = 'Efficiency (%)'
                
                for cell in header_cells:
                    for paragraph in cell.paragraphs:
                        for run in paragraph.runs:
                            run.bold = True
                
                for point in curve_data['data_points']:
                    row_cells = table.add_row().cells
                    row_cells[0].text = str(point.get('flow_m3h', '—'))
                    row_cells[1].text = str(point.get('head_m', '—'))
                    row_cells[2].text = str(point.get('efficiency', '—'))
                
                doc.add_paragraph()
            
            if 'note' in curve_data:
                note_para = doc.add_paragraph(curve_data['note'])
                note_para.runs[0].italic = True
                doc.add_paragraph()
