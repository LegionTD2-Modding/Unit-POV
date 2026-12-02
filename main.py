"""See the game from any unit: in first person from its head, or in third person orbiting it.
Right-click a unit, or select it and press a view key. The camera set for a unit type is kept
and used the next time a unit of that type is viewed."""
from proleak import camera, settings, store, ui, world
from proleak import input as keys

from .controls import KEYS, nudge
from .offsets import ORBIT, ORIGIN, Cameras

SHOW_UNIT = settings.add("show_unit", False, label="Show the unit", subtitle="In first person")
VIEW_KEY = settings.add("view_key", "V", type="key", label="First person key",
                        help="With a unit selected, enters first person; press it again, or Escape, to leave.")
THIRD_KEY = settings.add("third_key", "B", type="key", label="Third person key",
                         help="With a unit selected, enters third person; press it again, or Escape, to leave. "
                              "Drag with the middle mouse button to turn around the unit, and use the wheel "
                              "to move closer or further.")
MENU_ALT = settings.add("menu_alt", False, label="Menu on Alt + right-click",
                        help="Off: a right-click on a unit opens the view menu, in place of the ping wheel. "
                             "On: a plain right-click pings as usual, and Alt + right-click opens the menu.")
LOOK_H = settings.add("look_horizontal", 90, min=0, max=180, label="Look range, horizontal",
                      subtitle="First person, in degrees",
                      help="Drag with the middle mouse button to look left and right, up to half this angle "
                           "each way. 0 turns it off.")
LOOK_V = settings.add("look_vertical", 90, min=0, max=180, label="Look range, vertical",
                      subtitle="First person, in degrees",
                      help="Drag with the middle mouse button to look up and down, up to half this angle "
                           "each way. 0 turns it off.")
STEP = settings.add("step", 0.1, min=0.01, max=2, label="Camera step", subtitle="First person",
                    help="How far each arrow, Page Up or Page Down press moves the camera. Hold Shift for a "
                         "fifth of a step.")

offsets = Cameras(store.table("first_person"), ORIGIN)
orbits = Cameras(store.table("third_person"), ORBIT)

ui.unit_menu.add("First person view", lambda unit: start(unit, "first"), alt=MENU_ALT)
ui.unit_menu.add("Third person view", lambda unit: start(unit, "third"), alt=MENU_ALT)


def on_load(ctx):
    # The arrows and Page Up/Down move the first person camera; Home resets either view.
    for key in KEYS:
        keys.key(key, lambda ev: move(ev, False))
        keys.key(key, lambda ev: move(ev, True), shift=True)
    keys.key("Home", reset)


def on_timeout(where):
    # A handler that ran past its budget may have started a view it never kept.
    camera.end_view()


def first_person():
    """The first person view the plugin holds, or None."""
    view = camera.view()
    return view if view is not None and view.mode == "first" else None


def end(view):
    if view.mode == "third":
        orbits.set(view.type, (view.distance, view.pitch))
    view.end()


@keys.key(VIEW_KEY)
def first_key(ev):
    toggle("first")


@keys.key(THIRD_KEY)
def third_key(ev):
    toggle("third")


def toggle(mode):
    view = camera.view()
    if view is not None:
        end(view)
        if view.mode == mode:
            return
    selected = world.selected()
    if not selected:
        ui.toast("Select a unit, then press the view key.", header="Unit view")
        return
    start(selected[0], mode)


def start(unit, mode):
    view = camera.view()
    if view is not None:
        end(view)
    try:
        if mode == "first":
            camera.pov(unit, offset=offsets.get(unit.type), show_unit=SHOW_UNIT.value, look=(LOOK_H.value, LOOK_V.value))
        else:
            distance, pitch = orbits.get(unit.type)
            camera.third_person(unit, distance=distance, pitch=pitch)
    except ValueError as e:              # another plugin holds the view, or the unit just left
        ui.toast(str(e), header="Unit view")


@keys.key("Escape")
def leave(ev):
    view = camera.view()
    if view is not None:
        end(view)


@LOOK_H.on_change
@LOOK_V.on_change
def look_changed(value):
    view = first_person()
    if view is not None:
        view.look = (LOOK_H.value, LOOK_V.value)


@SHOW_UNIT.on_change
def show_changed(value):
    view = first_person()
    if view is not None:
        view.show_unit = value


def move(ev, fine):
    view = first_person()
    if view is not None:
        view.offset = nudge(view.offset, ev.key, STEP.value, fine)
        offsets.set(view.type, view.offset)


def reset(ev):
    view = camera.view()
    if view is None:
        return
    if view.mode == "first":
        offsets.reset(view.type)
        view.offset = offsets.get(view.type)
    else:
        orbits.reset(view.type)
        view.distance, view.pitch = orbits.get(view.type)
