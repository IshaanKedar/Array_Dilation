import os 
import tempfile
import time
import random
import matplotlib; matplotlib.use("Agg")  # Use non-interactive backend for environments without display
from ansys.aedt.core import Hfss
from timeit import default_timer as timer

start = timer()
AEDT_VERSION = "2024.1"
NUM_CORES = 10
NG_MODE = False

temp_folder = tempfile.TemporaryDirectory(dir = r"E:\research\AI_aided_array_synthesis\temp", prefix = "array_synth_", suffix=" .ansys")

Project_name = os.path.join(temp_folder.name, "array_synthesis.aedt")

hfss = Hfss(version = AEDT_VERSION, non_graphical=NG_MODE, project=Project_name, new_desktop = True, solution_type="Modal")

dipole_length = 10.9
dipole_width = 0.3
Substrate_height = 1.575
substrate_length = 20
substrate_width = 100

freq_range = ["8GHz", "12GHz"]
center_freq = "10GHz"
freq_step = "0.5GHz"
wavelength = 3e8 / 10e9
wavelength_mm = wavelength * 1e3

hfss.modeler.create_box([-substrate_length/2, -substrate_width/2, 0], [substrate_length, substrate_width, Substrate_height], "Substrate", "Duroid (tm)")

# Helper class for creating a dipole element + feed at an arbitrary center
class DipoleElement:
    def __init__(self, hfss, center, length, width, substrate_height, name):
        """center = [x,y,z] (z should equal substrate height)
        name = unique object name for the dipole
        """
        self.hfss = hfss
        self.center = center
        self.length = length
        self.width = width
        self.z = substrate_height
        self.name = name
        # small feed length used to subtract and define the feed port
        self.feed_length = 0.2

    def create(self):
        # compute lower-left corner from center
        origin = [self.center[0] - self.length/2, self.center[1] - self.width/2, self.z]
        self.hfss.modeler.create_rectangle(orientation="XY", origin=origin, sizes=[self.length, self.width], name=self.name)
        # create small rectangle to subtract (slot) and then the feed rectangle for the port
        sub_origin = [self.center[0] - self.feed_length/2, self.center[1] - self.width/2, self.z]
        sub_name = f"subtract_{self.name}"
        feed_name = f"Feed_{self.name}"
        self.hfss.modeler.create_rectangle(orientation="XY", origin=sub_origin, sizes=[self.feed_length, self.width], name=sub_name)
        self.hfss.modeler.subtract(self.name, sub_name, keep_originals=False)
        # recreate the feed rectangle (used for lumped port assignment)
        self.hfss.modeler.create_rectangle(orientation="XY", origin=sub_origin, sizes=[self.feed_length, self.width], name=feed_name)
        # assignments
        self.hfss.assign_perfect_e(assignment=self.name)
        self.hfss.lumped_port(assignment=feed_name, reference=self.name, integration_line=self.hfss.AxisDir.XNeg, impedance=50, name=f"LumpedPort_{self.name}")
        return self.name, feed_name
    
    
def sources_setup():
    port_names = hfss.excitations
    sources = {}
    for i in port_names:
        sources[i] = ("1W","0deg")

    hfss.edit_sources(sources)

def array_dilation(y_position):
    # Placeholder for array dilation logic
    N = random.randint(-1,1)
    print(N)
    if N == 0:
        y_pos_new = y_position
        return y_pos_new
    elif N == 1:
        y_pos_new = y_position + (5/100)*(0.5*wavelength_mm)
        return y_pos_new
    else:
        y_pos_new = y_position - (5/100)*(0.5*wavelength_mm)
        return y_pos_new

# Example: place a small random array of dipoles on the substrate
random.seed(0)
num_dipoles = 5
# x_min = -substrate_length/2 + dipole_length/2
# x_max = substrate_length/2 - dipole_length/2
# y_min = -substrate_width/2 + dipole_width/2
# y_max = substrate_width/2 - dipole_width/2

y_positions = [(i-(num_dipoles-1)/2) * (0.5*wavelength_mm) for i in range(num_dipoles)]

dipole_objects = []
for i,cy in enumerate(y_positions):
    print(f"Placing dipole {i+1} at y = {cy} mm")
   
    cx = 0
    cy = array_dilation(cy)

    name = f"Dipole{i+1}"
    dip = DipoleElement(hfss, [cx, cy, Substrate_height], dipole_length, dipole_width, Substrate_height, name)
    dip.create()
    dipole_objects.append(dip)

hfss.create_open_region(frequency = center_freq)
sources_setup()  #setting all sources to 1W, 0deg
setup = hfss.create_setup(setup_type="HFSSDriven", freq=center_freq)
sweep = setup.add_sweep(sweep_type = "interpolating", RangeStart = freq_range[0], RangeEnd = freq_range[1], RangeStep = freq_step, SaveFields = True)
# setup.analyze()
# spar_plot = hfss.create_scattering(plot="Return Loss", sweep = sweep.name)
# import matplotlib
# matplotlib.use("Agg")  # use non-interactive backend for saving files
# import matplotlib.pyplot as plt

# ts_list = hfss.get_touchstone_data(setup=setup.name, sweep=sweep.name)

# if ts_list:
#     ts = ts_list[0]
#     fig, ax = plt.subplots()
#     # plot S11 and S22 (example: loop over return losses)
#     for i, pname in enumerate(ts.port_names):
#         ts.plot_s_db(i, i, ax=ax, logx=True, show_legend=True)
#     ax.set_title("Return Loss")
#     fig.savefig(r"E:\research\AI_aided_array_synthesis\hfss_saves\return_loss.png", dpi=200)
#     plt.close(fig)

# variations = hfss.available_variations.nominal_values
# variations["Freq"] = [center_freq]
# variations["Theta"] = ["All"]
# variations["Phi"] = ["All"]
# elevation_ffd_plot = hfss.post.create_report(expressions="db(GainTheta)",
#                                              setup_sweep_name=sweep.name,
#                                              variations=variations,
#                                              primary_sweep_variable="Theta",
#                                              context="Elevation",           # Far-field setup is pre-defined.
#                                              report_category="Far Fields",
#                                              plot_type="Radiation Pattern",
#                                              plot_name="Elevation Gain (dB)"
#                                             )
# elevation_ffd_plot.children["Legend"].properties["Show Trace Name"] = False
# elevation_ffd_plot.children["Legend"].properties["Show Solution Name"] = False

# report3d = elevation_ffd_plot.get_solution_data()
# # ensure non-interactive backend is set earlier:
# # import matplotlib; matplotlib.use("Agg")

# newplot = report3d.plot_3d(snapshot_path=r"E:\research\AI_aided_array_synthesis\hfss_saves\elevation_gain_3d.png", show=False, size=(1920,1440))
hfss.save_project(file_name = r"E:\research\AI_aided_array_synthesis\hfss_saves\array_synthesis.aedt")
print(hfss.units.length)
print(hfss.units.frequency)

hfss.release_desktop()

time.sleep(3)
temp_folder.cleanup()
stop = timer()
print(f"Elapsed time: {stop - start} seconds")

