import os 
import tempfile
import time
import matplotlib; matplotlib.use("Agg")  # Use non-interactive backend for environments without display
from ansys.aedt.core import Hfss

AEDT_VERSION = "2024.1"
NUM_CORES = 10
NG_MODE = False

temp_folder = tempfile.TemporaryDirectory(dir = r"E:\research\AI_aided_array_synthesis\temp", prefix = "array_synth_", suffix=" .ansys")

Project_name = os.path.join(temp_folder.name, "array_synthesis.aedt")

hfss = Hfss(version = AEDT_VERSION, non_graphical=NG_MODE, project=Project_name, new_desktop = True, solution_type="Modal")

dipole_length = 10.9
dipole_width = 0.3
Substrate_height = 1.575
substrate_length = 100
substrate_width = 20

freq_range = ["8GHz", "12GHz"]
center_freq = "10GHz"
freq_step = "0.5GHz"

hfss.modeler.create_box([-substrate_length/2, -substrate_width/2, 0], [substrate_length, substrate_width, Substrate_height], "Substrate", "Duroid (tm)")
hfss.modeler.create_rectangle(orientation="XY",origin=[-dipole_length/2, -dipole_width/2, Substrate_height], sizes= [dipole_length, dipole_width], name="Dipole1")

hfss.modeler.create_rectangle(orientation="XY",origin = [-0.1,-dipole_width/2,Substrate_height], sizes = [0.2, dipole_width], name = "subtract")
hfss.modeler.subtract("Dipole1", "subtract",keep_originals=False)
hfss.modeler.create_rectangle(orientation="XY",origin = [-0.1,-dipole_width/2,Substrate_height], sizes = [0.2, dipole_width], name = "Feed1")
hfss.assign_perfect_e(assignment="Dipole1")
hfss.lumped_port(assignment="Feed1",reference="Dipole1", integration_line=hfss.AxisDir.XNeg,impedance = 50)

hfss.create_open_region(frequency = center_freq)

setup = hfss.create_setup(setup_type="HFSSDriven", freq=center_freq)
sweep = setup.add_sweep(sweep_type = "interpolating", RangeStart = freq_range[0], RangeEnd = freq_range[1], RangeStep = freq_step, SaveFields = True)
setup.analyze()
spar_plot = hfss.create_scattering(plot="Return Loss", sweep = sweep.name)
import matplotlib
matplotlib.use("Agg")  # use non-interactive backend for saving files
import matplotlib.pyplot as plt

ts_list = hfss.get_touchstone_data(setup=setup.name, sweep=sweep.name)

if ts_list:
    ts = ts_list[0]
    fig, ax = plt.subplots()
    # plot S11 and S22 (example: loop over return losses)
    for i, pname in enumerate(ts.port_names):
        ts.plot_s_db(i, i, ax=ax, logx=True, show_legend=True)
    ax.set_title("Return Loss")
    fig.savefig(r"E:\research\AI_aided_array_synthesis\hfss_saves\return_loss.png", dpi=200)
    plt.close(fig)

variations = hfss.available_variations.nominal_values
variations["Freq"] = [center_freq]
variations["Theta"] = ["All"]
variations["Phi"] = ["All"]
elevation_ffd_plot = hfss.post.create_report(expressions="db(GainTheta)",
                                             setup_sweep_name=sweep.name,
                                             variations=variations,
                                             primary_sweep_variable="Theta",
                                             context="Elevation",           # Far-field setup is pre-defined.
                                             report_category="Far Fields",
                                             plot_type="Radiation Pattern",
                                             plot_name="Elevation Gain (dB)"
                                            )
elevation_ffd_plot.children["Legend"].properties["Show Trace Name"] = False
elevation_ffd_plot.children["Legend"].properties["Show Solution Name"] = False

report3d = elevation_ffd_plot.get_solution_data()
# ensure non-interactive backend is set earlier:
# import matplotlib; matplotlib.use("Agg")

newplot = report3d.plot_3d(snapshot_path=r"E:\research\AI_aided_array_synthesis\hfss_saves\elevation_gain_3d.png", show=False, size=(1920,1440))
hfss.save_project(file_name = r"E:\research\AI_aided_array_synthesis\hfss_saves\array_synthesis.aedt")
print(hfss.units.length)
print(hfss.units.frequency)

hfss.release_desktop()

time.sleep(3)
temp_folder.cleanup()


