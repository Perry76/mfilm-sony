package com.github.mfilm.xpan;

import com.sony.scalar.sysutil.ScalarInput;

import java.lang.reflect.Field;
import java.lang.reflect.Modifier;
import java.util.HashMap;
import java.util.Map;

/** A key's name as Sony's ScalarInput has it (ISV_KEY_CUSTOM1 ...), for the log. */
final class Keys {
    private static Map<Integer, String> names;

    private Keys() {}

    static synchronized String name(int scanCode) {
        if (names == null) {
            names = new HashMap<Integer, String>();
            try {
                for (Field f : ScalarInput.class.getFields()) {
                    if (f.getType() != int.class || !Modifier.isStatic(f.getModifiers())) continue;
                    String n = f.getName();
                    if (!n.startsWith("ISV_KEY_") && !n.startsWith("ISV_DIAL_")) continue;
                    Integer v = f.getInt(null);
                    if (!names.containsKey(v)) names.put(v, n.substring(4));
                }
            } catch (Throwable t) {
                Log.error("key names", t);
            }
        }
        String n = names.get(scanCode);
        return n != null ? n : "?";
    }
}
