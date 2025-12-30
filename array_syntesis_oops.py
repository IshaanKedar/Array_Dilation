import os
import tempfile
import time
import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
from ansys.aedt.core import Hfss


class HFSSDipoleSimulation:
    def __init__(
        self,
        aedt_version="2024.1",
        non_graphical=False,
        num_cores=10,
        base_temp_dir=r"E:\research\AI_aided_array_synthesis\temp",
        save_dir=r"E:\research\AI_aided_array_synthesis\hfss_saves"
    ):
        self.aedt_version = aedt_version
        self.non_graphical = non_graphical
        self.num_cores = num_cores
        self.save_dir = save_dir

        self.temp_folder = tempfile.TemporaryDirectory(
            dir=base_temp_dir,
            prefix="array_synth_",
            suffix=".ansys"
        )

        self.project_name = os.path.join(
            self.temp_folder.name, "array_synthesis.aedt"
        )

        self.hfss = None
        self.setup = None
        self.sweep = None

    # -------------------------------------------------
    # HFSS INITIALIZATION
    # -------------------------------------------------
    def launch_hfss(self):
        self.hfss = Hfss(
            version=self.aedt_version,
            non_graphical=self.non_graphical,
            project=self.project_name,
            new_desktop=True,
            solution_type="Modal"
        )

    # -------------------------------------------------
    # GEOMETRY CREATION
    # -------------------------------------------------
    def create_geometry(
        self,
        dipole_length=10.9,
        dipole_width=0.3,
        substrate_height=1.575,
        substrate_length=100,
        substrate_width=20
    ):
        self.hfss.modeler.create_box(
            [-substrate_length / 2, -substrate_width / 2, 0],
            [substrate_length, substrate_width, substrate_height],
            name="Substrate",
            matname="Duroid (tm)"
        )

        self.hfss.modeler.create_rectangle(
            orientation="XY",
            origin=[-dipole_length / 2, -dipole_width / 2, substrate_height],
            sizes=[dipole_length, dipole_width],
            name="Dipole1"
        )

        self.hfss.modeler.create_rectangle(
            orientation="XY",
            origin=[-0.1, -dipole_width / 2, substrate_height],
            sizes=[0.2, dipole_width],
            name="Subtract"
        )

        self.hfss.modeler.subtract(
            blank_list="Dipole1",
            tool_list="Subtract",
            keep_originals=False
        )

        self.hfss.modeler.create_rectangle(
            orientation="XY",
            origin=[-0.1, -dipole_width / 2, substrate_height],
            sizes=[0.2, dipole_width],
            name="Feed1"
        )

    # -------------------------------------------------
    # BOUNDARIES & PORTS
    # -------------------------------------------------
    def assign_boundaries(self):
        self.hfss.assign_perfect_e("Dipole1")

        self.hfss.lumped_port(
            assignment="Feed1",
            reference="Dipole1",
            integration_line=self.hfss.AxisDir.XNeg,
            impedance=50
        )

    # -------------------------------------------------
    # SOLUTION SETUP
    # -------------------------------------------------
    def setup_simulation(
        self,
        center_freq="10GHz",
        freq_start="8GHz",
        freq_stop="12GHz",
        freq_step="0.5GHz"
    ):
        self.hfss.create_open_region(frequency=center_freq)

        self.setup = self.hfss.create_setup(
            setup_type="HFSSDriven",
            freq=center_freq
        )

        self.sweep = self.setup.add_sweep(
            sweep_type="interpolating",
            RangeStart=freq_start,
            RangeEnd=freq_stop,
            RangeStep=freq_step,
            SaveFields=True
        )

    # -------------------------------------------------
    # RUN ANALYSIS
    # -------------------------------------------------
    def analyze(self):
        self.setup.analyze()

    # -------------------------------------------------
    # POST-PROCESSING: S-PARAMETERS
    # -------------------------------------------------
    def plot_return_loss(self):
        ts_list = self.hfss.get_touchstone_data(
            setup=self.setup.name,
            sweep=self.sweep.name
        )

        if not ts_list:
            return

        ts = ts_list[0]
        fig, ax = plt.subplots()

        for i, _ in enumerate(ts.port_names):
            ts.plot_s_db(i, i, ax=ax, logx=True, show_legend=True)

        ax.set_title("Return Loss")
        fig.savefig(
            os.path.join(self.save_dir, "return_loss.png"),
            dpi=200
        )
        plt.close(fig)

    # -------------------------------------------------
    # POST-PROCESSING: FAR FIELD
    # -------------------------------------------------
    def plot_elevation_pattern(self, center_freq="10GHz"):
        variations = self.hfss.available_variations.nominal_values
        variations["Freq"] = [center_freq]
        variations["Theta"] = ["All"]
        variations["Phi"] = ["All"]

        report = self.hfss.post.create_report(
            expressions="db(GainTheta)",
            setup_sweep_name=self.sweep.name,
            variations=variations,
            primary_sweep_variable="Theta",
            context="Elevation",
            report_category="Far Fields",
            plot_type="Radiation Pattern",
            plot_name="Elevation Gain (dB)"
        )

        report.children["Legend"].properties["Show Trace Name"] = False
        report.children["Legend"].properties["Show Solution Name"] = False

        solution_data = report.get_solution_data()
        solution_data.plot_3d(
            snapshot_path=os.path.join(
                self.save_dir, "elevation_gain_3d.png"
            ),
            show=False,
            size=(1920, 1440)
        )

    # -------------------------------------------------
    # SAVE & CLEANUP
    # -------------------------------------------------
    def save_and_close(self):
        self.hfss.save_project(
            file_name=os.path.join(self.save_dir, "array_synthesis.aedt")
        )

        print(self.hfss.units.length)
        print(self.hfss.units.frequency)

        self.hfss.release_desktop()
        time.sleep(3)
        self.temp_folder.cleanup()


# =====================================================
# MAIN EXECUTION
# =====================================================
if __name__ == "__main__":
    sim = HFSSDipoleSimulation(non_graphical=False)

    sim.launch_hfss()
    sim.create_geometry()
    sim.assign_boundaries()
    sim.setup_simulation()
    sim.analyze()
    sim.plot_return_loss()
    sim.plot_elevation_pattern()
    sim.save_and_close()
