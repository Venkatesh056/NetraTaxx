"""
Utility: Convert between graph formats for GNN training
Wraps scripts/datasets/graph_builder.py for use in the GNN pipeline
"""
from pathlib import Path
import sys

# Import the standalone graph builder
builder_path = Path(__file__).resolve().parents[3] / "scripts" / "datasets"
sys.path.insert(0, str(builder_path))

try:
    from graph_builder import build_pyg_data, to_heterodata, build_networkx_graph, compute_company_features, read_inputs
    
    __all__ = [
        'build_pyg_data',
        'to_heterodata', 
        'build_networkx_graph',
        'compute_company_features',
        'read_inputs'
    ]
    
except ImportError as e:
    print(f"Warning: Could not import graph_builder from scripts/datasets: {e}")
    print("Make sure scripts/datasets/graph_builder.py exists")
    
    # Provide stubs
    def build_pyg_data(*args, **kwargs):
        raise NotImplementedError("graph_builder not available")
    
    __all__ = ['build_pyg_data']
