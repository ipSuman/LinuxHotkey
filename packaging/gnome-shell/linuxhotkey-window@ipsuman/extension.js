import Gio from 'gi://Gio';
import Meta from 'gi://Meta';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const BUS_NAME = 'org.linuxhotkey.WindowInfo';
const OBJECT_PATH = '/org/linuxhotkey/WindowInfo';

const DBUS_XML = `
<node>
  <interface name="org.linuxhotkey.WindowInfo">
    <method name="GetActiveWindow">
      <arg type="s" direction="out" name="window_json"/>
    </method>
    <method name="GetWindows">
      <arg type="s" direction="out" name="windows_json"/>
    </method>
    <method name="FocusWindow">
      <arg type="s" direction="in" name="window_id"/>
      <arg type="b" direction="out" name="success"/>
    </method>
    <method name="MinimizeWindow">
      <arg type="s" direction="in" name="window_id"/>
      <arg type="b" direction="out" name="success"/>
    </method>
    <method name="MaximizeWindow">
      <arg type="s" direction="in" name="window_id"/>
      <arg type="b" direction="in" name="maximized"/>
      <arg type="b" direction="out" name="success"/>
    </method>
    <method name="CloseWindow">
      <arg type="s" direction="in" name="window_id"/>
      <arg type="b" direction="out" name="success"/>
    </method>
  </interface>
</node>`;

function describeWindow(window) {
    const rect = window.get_frame_rect();
    const appId = window.get_gtk_application_id() ?? '';
    const wmClass = window.get_wm_class() ?? '';

    return {
        id: String(window.get_stable_sequence()),
        title: window.get_title() ?? '',
        app_id: appId,
        wm_class: wmClass,
        x: rect.x,
        y: rect.y,
        width: rect.width,
        height: rect.height,
        maximized: window.get_maximized() !== 0,
        fullscreen: window.is_fullscreen(),
    };
}

function findWindowById(windowId) {
    if (typeof windowId !== 'string' || windowId.length === 0 || ![...windowId].every(char => char >= '0' && char <= '9'))
        return null;

    const windows = global.display.get_tab_list(Meta.TabList.NORMAL_ALL, null);
    return windows.find(window =>
        String(window.get_stable_sequence()) === windowId
    ) ?? null;
}

export default class LinuxHotkeyWindowInfo extends Extension {
    enable() {
        this._dbusObject = Gio.DBusExportedObject.wrapJSObject(DBUS_XML, this);
        this._dbusObject.export(Gio.DBus.session, OBJECT_PATH);
        this._nameOwner = Gio.bus_own_name(
            Gio.BusType.SESSION,
            BUS_NAME,
            Gio.BusNameOwnerFlags.NONE,
            null,
            null,
            null
        );
    }

    disable() {
        if (this._nameOwner) {
            Gio.bus_unown_name(this._nameOwner);
            this._nameOwner = 0;
        }

        if (this._dbusObject) {
            this._dbusObject.unexport();
            this._dbusObject = null;
        }
    }

    GetActiveWindow() {
        const window = global.display.focus_window;
        return JSON.stringify(window ? describeWindow(window) : null);
    }

    GetWindows() {
        const windows = global.display.get_tab_list(Meta.TabList.NORMAL_ALL, null);
        return JSON.stringify(windows.map(describeWindow));
    }

    FocusWindow(windowId) {
        const window = findWindowById(windowId);
        if (!window)
            return false;

        window.activate(global.get_current_time());
        return true;
    }

    MinimizeWindow(windowId) {
        const window = findWindowById(windowId);
        if (!window)
            return false;

        window.minimize();
        return true;
    }

    MaximizeWindow(windowId, maximized) {
        const window = findWindowById(windowId);
        if (!window)
            return false;

        if (maximized)
            window.maximize(Meta.MaximizeFlags.BOTH);
        else
            window.unmaximize(Meta.MaximizeFlags.BOTH);

        return true;
    }

    CloseWindow(windowId) {
        const window = findWindowById(windowId);
        if (!window)
            return false;

        // Ask the application to close normally; never force-terminate it.
        window.delete(global.get_current_time());
        return true;
    }
}
