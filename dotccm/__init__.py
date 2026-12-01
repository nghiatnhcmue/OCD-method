import cdlib  # nạp libgomp của hệ thống trước POT

from dotccm.algorithm import (CONFIG, CONFIG_V2, load_config, phase_one, phase_one_cover, phase_two,
                              phase_two_pvalues, run)
from dotccm.graph import canonical_graph
