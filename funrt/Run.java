import java.lang.reflect.InvocationTargetException;
import java.lang.reflect.Method;
import java.util.Arrays;

public class Run {
    public static void main(String[] a) throws Exception {
        Class<?> c = Class.forName(a[0]);
        Method m = null;
        for (Method x : c.getDeclaredMethods()) {
            if (x.getName().equals(a[1])) m = x;
        }
        Class<?>[] pt = m.getParameterTypes();
        Object[] v = new Object[pt.length];
        for (int i = 0; i < pt.length; i++) {
            String s = a[i + 2];
            if (s.startsWith("[")) {
                String t = s.substring(1, s.length() - 1).trim();
                int[] d = t.isEmpty() ? new int[0]
                    : Arrays.stream(t.split(",")).mapToInt(z -> Integer.parseInt(z.trim())).toArray();
                v[i] = ImmutableIntArray.of(d);
            } else {
                v[i] = Integer.parseInt(s);
            }
        }
        try {
            Object r = m.invoke(null, v);
            if (r instanceof int[]) {
                System.out.println(Arrays.toString((int[]) r));
            } else if (r instanceof ImmutableIntArray) {
                ImmutableIntArray x = (ImmutableIntArray) r;
                StringBuilder sb = new StringBuilder("[");
                for (int i = 0; i < x.length(); i++) {
                    sb.append(i > 0 ? ", " : "").append(x.get(i));
                }
                System.out.println(sb.append("]"));
            } else {
                System.out.println(r);
            }
        } catch (InvocationTargetException e) {
            System.out.println("exception: " + e.getCause());
            System.exit(1);
        }
    }
}
