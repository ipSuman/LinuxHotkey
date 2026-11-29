import Gio from 'gi://Gio';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

const BUS_NAME = 'org.linuxhotkey.WindowInfo';
const OBJECT_PATH = '/org/linuxhotkey/WindowInfo';
const INTERFACE_NAME = 'org.linuxhotkey.WindowInfo';

const DBUS_XML = `
<node>
  <interface name="org.linuxhotkey.WindowInfo">
    <method name="GetActiveWindow">
      <arg type="s" direction="out" name="window_json"/>
    </method>
  </interface>
</node>`;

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
        if (!window)
            return JSON.stringify(null);

        const rect = window.get_frame_rect();
        const appId = window.get_gtk_application_id() ?? '';
        const wmClass = window.get_wm_class() ?? '';
        const maximized = window.get_maximized() !== 0;

        return JSON.stringify({
            title: window.get_title() ?? '',
            app_id: appId,
            wm_class: wmClass,
            x: rect.x,
            y: rect.y,
            width: rect.width,
            height: rect.height,
            maximized,
            fullscreen: window.is_fullscreen(),
        });
    }
}
