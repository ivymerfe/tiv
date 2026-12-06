//
// Source code recreated from a .class file by IntelliJ IDEA
// (powered by Fernflower decompiler)
//

import java.util.Arrays;

public final class ImmutableIntArray {
    private final int[] data;

    private ImmutableIntArray(int[] var1) {
        this.data = var1;
    }

    public static ImmutableIntArray of(int... var0) {
        return copyOf(var0);
    }

    public static ImmutableIntArray copyOf(int[] var0) {
        return new ImmutableIntArray((int[])var0.clone());
    }

    public int length() {
        return this.data.length;
    }

    public int get(int var1) {
        return this.data[var1];
    }

    public ImmutableIntArray with(int var1, int var2) {
        if (var1 < 0) {
            throw new ArrayIndexOutOfBoundsException(var1);
        } else if (var1 == Integer.MAX_VALUE) {
            throw new OutOfMemoryError("Required array length exceeds the JVM limit");
        } else {
            int[] var3 = Arrays.copyOf(this.data, Math.max(this.data.length, var1 + 1));
            var3[var1] = var2;
            return new ImmutableIntArray(var3);
        }
    }
}
