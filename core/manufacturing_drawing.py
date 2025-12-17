import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Arc

class ManufacturingDrawing:
    def __init__(self, impeller, blade_design):
        self.impeller = impeller
        self.blade_design = blade_design
        
    def create_technical_drawing(self, filename='technical_drawing.pdf'):
        """Create complete technical drawing with multiple views"""
        fig = plt.figure(figsize=(16, 12))
        
        # Front view (meridional)
        ax1 = plt.subplot(2, 2, 1)
        self.draw_meridional_view(ax1)
        
        # Top view (blade layout)
        ax2 = plt.subplot(2, 2, 2)
        self.draw_top_view(ax2)
        
        # Section view
        ax3 = plt.subplot(2, 2, 3)
        self.draw_section_view(ax3)
        
        # Dimension table
        ax4 = plt.subplot(2, 2, 4)
        self.draw_dimension_table(ax4)
        
        plt.tight_layout()
        plt.savefig(filename, dpi=300, bbox_inches='tight')
        plt.close()
        
        return filename
    
    def draw_meridional_view(self, ax):
        """Draw meridional cross-section with dimensions"""
        hub = self.impeller.hub_curve * 1000
        shroud = self.impeller.shroud_curve * 1000
        
        # Draw profiles
        ax.plot(hub[:,0], hub[:,1], 'k-', linewidth=2, label='Hub')
        ax.plot(shroud[:,0], shroud[:,1], 'k-', linewidth=2, label='Shroud')
        ax.plot(hub[:,0], -hub[:,1], 'k-', linewidth=2)
        ax.plot(shroud[:,0], -shroud[:,1], 'k-', linewidth=2)
        
        # Dimensions
        d1 = self.impeller.dimensions['d1'] * 1000
        d2 = self.impeller.dimensions['d2'] * 1000
        b2 = self.impeller.dimensions['b2'] * 1000
        dh = self.impeller.pump.hub_dia_m * 1000
        
        # Dimension lines
        self.add_dimension_line(ax, shroud[0,0], d1/2, shroud[0,0]+10, d1/2, f'Ø{d1:.1f}', 'vertical')
        self.add_dimension_line(ax, shroud[-1,0], d2/2, shroud[-1,0]+10, d2/2, f'Ø{d2:.1f}', 'vertical')
        self.add_dimension_line(ax, hub[-1,0], hub[-1,1], shroud[-1,0], shroud[-1,1], f'{b2:.1f}', 'vertical')
        
        if dh > 0:
            self.add_dimension_line(ax, hub[0,0]-10, dh/2, hub[0,0]-10, 0, f'Ø{dh:.1f}', 'vertical')
        
        ax.set_xlabel('Axial Position [mm]')
        ax.set_ylabel('Radial Position [mm]')
        ax.set_title('MERIDIONAL VIEW', fontweight='bold')
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)
        ax.axhline(y=0, color='k', linestyle='--', linewidth=0.5)
        
    def draw_top_view(self, ax):
        """Draw top view showing blade arrangement"""
        d1 = self.impeller.dimensions['d1'] * 1000
        d2 = self.impeller.dimensions['d2'] * 1000
        n_blades = self.impeller.velocity_triangle['Z']
        
        # Draw circles
        circle_d1 = plt.Circle((0, 0), d1/2, fill=False, edgecolor='k', linewidth=1.5, linestyle='--')
        circle_d2 = plt.Circle((0, 0), d2/2, fill=False, edgecolor='k', linewidth=2)
        ax.add_patch(circle_d1)
        ax.add_patch(circle_d2)
        
        # Draw blades
        for i in range(n_blades):
            angle = i * 360 / n_blades
            angle_rad = np.radians(angle)
            
            # Simplified blade representation
            r1, r2 = d1/2, d2/2
            
            # Draw blade as arc
            blade_angle = 30  # Simplified wrap angle
            arc = Arc((0, 0), d1 + (d2-d1)/2, d1 + (d2-d1)/2, 
                     angle=0, theta1=angle-blade_angle/2, theta2=angle+blade_angle/2,
                     color='k', linewidth=2)
            ax.add_patch(arc)
        
        # Annotations
        ax.text(0, d2/2 + 5, f'Ø{d2:.1f}', ha='center', fontsize=10, fontweight='bold')
        ax.text(0, d1/2 + 3, f'Ø{d1:.1f}', ha='center', fontsize=9)
        ax.text(d2/2 + 5, 0, f'Z = {n_blades} blades', fontsize=10, fontweight='bold')
        
        ax.set_xlabel('X [mm]')
        ax.set_ylabel('Y [mm]')
        ax.set_title('TOP VIEW (BLADE ARRANGEMENT)', fontweight='bold')
        ax.set_aspect('equal')
        ax.grid(True, alpha=0.3)
        ax.set_xlim(-d2/2-15, d2/2+15)
        ax.set_ylim(-d2/2-15, d2/2+15)
        
    def draw_section_view(self, ax):
        """Draw section view showing blade profile"""
        # Get blade angles
        beta1 = self.impeller.velocity_triangle['beta1']
        beta2 = self.impeller.velocity_triangle['beta2']
        
        # Draw simplified blade profile
        r = np.linspace(0, 1, 50)
        beta = beta1 + (beta2 - beta1) * r
        
        ax.plot(r, beta, 'k-', linewidth=2)
        ax.axhline(y=beta1, color='r', linestyle='--', linewidth=1, label=f'β₁ = {beta1:.1f}°')
        ax.axhline(y=beta2, color='b', linestyle='--', linewidth=1, label=f'β₂ = {beta2:.1f}°')
        
        # Blade thickness
        if self.blade_design:
            t_inlet = self.blade_design.blade_data.get('t_inlet', 3)
            t_outlet = self.blade_design.blade_data.get('t_outlet', 2)
            ax.text(0.1, beta1+2, f't = {t_inlet:.1f} mm', fontsize=9)
            ax.text(0.9, beta2-2, f't = {t_outlet:.1f} mm', fontsize=9)
        
        ax.set_xlabel('Normalized Meridional Distance')
        ax.set_ylabel('Blade Angle β [°]')
        ax.set_title('BLADE ANGLE DISTRIBUTION', fontweight='bold')
        ax.legend()
        ax.grid(True, alpha=0.3)
        
    def draw_dimension_table(self, ax):
        """Draw table with key dimensions and tolerances"""
        ax.axis('off')
        
        # Get dimensions
        dims = self.impeller.dimensions
        vt = self.impeller.velocity_triangle
        
        table_data = [
            ['PARAMETER', 'VALUE', 'TOLERANCE', 'UNIT'],
            ['Inlet Diameter (d1)', f'{dims["d1"]*1000:.2f}', '±0.1', 'mm'],
            ['Outlet Diameter (d2)', f'{dims["d2"]*1000:.2f}', '±0.1', 'mm'],
            ['Outlet Width (b2)', f'{dims["b2"]*1000:.2f}', '±0.05', 'mm'],
            ['Hub Diameter', f'{self.impeller.pump.hub_dia_m*1000:.2f}', '±0.1', 'mm'],
            ['Number of Blades (Z)', f'{vt["Z"]}', '-', '-'],
            ['Inlet Blade Angle (β1)', f'{vt["beta1"]:.1f}', '±1', '°'],
            ['Outlet Blade Angle (β2)', f'{vt["beta2"]:.1f}', '±1', '°'],
            ['Specific Speed (nq)', f'{dims["nq"]:.1f}', '-', '-'],
            ['Rotational Speed (n)', f'{self.impeller.pump.n_rpm:.0f}', '-', 'rpm'],
            ['Flow Rate (Q)', f'{self.impeller.pump.Q_m3h:.1f}', '-', 'm³/h'],
            ['Head (H)', f'{self.impeller.pump.H:.1f}', '-', 'm'],
        ]
        
        if self.blade_design:
            bd = self.blade_design.blade_data
            table_data.extend([
                ['Wrap Angle', f'{bd.get("wrap_angle", 0):.1f}', '±2', '°'],
                ['Blade Loading', f'{bd.get("blade_loading", 0):.3f}', '-', '-'],
            ])
        
        # Create table
        table = ax.table(cellText=table_data, cellLoc='left', loc='center',
                        colWidths=[0.35, 0.25, 0.2, 0.2])
        table.auto_set_font_size(False)
        table.set_fontsize(9)
        table.scale(1, 2)
        
        # Style header row
        for i in range(4):
            table[(0, i)].set_facecolor('#4472C4')
            table[(0, i)].set_text_props(weight='bold', color='white')
        
        # Alternate row colors
        for i in range(1, len(table_data)):
            for j in range(4):
                if i % 2 == 0:
                    table[(i, j)].set_facecolor('#E7E6E6')
        
        ax.set_title('DESIGN SPECIFICATIONS', fontweight='bold', fontsize=12, pad=20)
        
        # Add notes
        notes = "NOTES:\n1. All dimensions in mm unless specified\n2. Material: Stainless Steel 316\n3. Surface finish: Ra 0.8 μm\n4. Balance grade: G2.5"
        ax.text(0.5, -0.15, notes, transform=ax.transAxes, fontsize=8,
               verticalalignment='top', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
        
    def add_dimension_line(self, ax, x1, y1, x2, y2, text, orientation='horizontal'):
        """Add dimension line with arrows and text"""
        # Draw line
        ax.plot([x1, x2], [y1, y2], 'k-', linewidth=0.8)
        
        # Draw arrows
        arrow_size = 1
        if orientation == 'horizontal':
            ax.plot([x1, x1+arrow_size], [y1, y1], 'k-', linewidth=0.8)
            ax.plot([x2, x2-arrow_size], [y2, y2], 'k-', linewidth=0.8)
        else:
            ax.plot([x1, x1], [y1, y1+arrow_size], 'k-', linewidth=0.8)
            ax.plot([x2, x2], [y2, y2-arrow_size], 'k-', linewidth=0.8)
        
        # Add text
        mid_x, mid_y = (x1+x2)/2, (y1+y2)/2
        ax.text(mid_x, mid_y, text, fontsize=8, fontweight='bold',
               bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='black'))
    
    def export_dxf(self, filename='impeller.dxf'):
        """Export 2D drawing in DXF format (simplified)"""
        with open(filename, 'w') as f:
            f.write("0\nSECTION\n2\nHEADER\n")
            f.write("9\n$ACADVER\n1\nAC1015\n")
            f.write("0\nENDSEC\n")
            f.write("0\nSECTION\n2\nENTITIES\n")
            
            # Draw hub curve
            hub = self.impeller.hub_curve * 1000
            for i in range(len(hub)-1):
                f.write("0\nLINE\n8\n0\n")
                f.write(f"10\n{hub[i,0]:.3f}\n20\n{hub[i,1]:.3f}\n30\n0.0\n")
                f.write(f"11\n{hub[i+1,0]:.3f}\n21\n{hub[i+1,1]:.3f}\n31\n0.0\n")
            
            # Draw shroud curve
            shroud = self.impeller.shroud_curve * 1000
            for i in range(len(shroud)-1):
                f.write("0\nLINE\n8\n0\n")
                f.write(f"10\n{shroud[i,0]:.3f}\n20\n{shroud[i,1]:.3f}\n30\n0.0\n")
                f.write(f"11\n{shroud[i+1,0]:.3f}\n21\n{shroud[i+1,1]:.3f}\n31\n0.0\n")
            
            f.write("0\nENDSEC\n0\nEOF\n")
        
        return filename