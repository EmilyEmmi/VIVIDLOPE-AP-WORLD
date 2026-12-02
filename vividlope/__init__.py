#from . import components as components
from .world import VividlopeWorld as VividlopeWorld
from worlds.LauncherComponents import components, Component, Type
from multiprocessing import Process

def run_client():
    print("running vividlope proxy")
    from .client import main  # lazy import

    p = Process(target=main)
    p.start()

components.append(
    Component(
        "VIVIDLOPE Proxy",
        func=run_client,
        component_type=Type.CLIENT,
        game_name="VIVIDLOPE",
        supports_uri=True,
    )
)