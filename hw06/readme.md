# HW06

## 1. abs

```funny
abs(x: int)
  requires x >= -2147483647
  returns y: int
  ensures y >= 0 and (y == x or y == -x)
  if (x > 0) y = x; else y = -x;
```

`P ≡ x ≥ −2³¹+1`, `Q ≡ y ≥ 0 ∧ (y = x ∨ y = −x)`, `D ≡ x ≠ −2³¹`.

wp:

- `wp(y = x, Q) = x ≥ 0`
- `wp(y = −x, Q) = D ∧ x ≤ 0`
- `wp(if, Q) = (x > 0 → x ≥ 0) ∧ (x ≤ 0 → D ∧ x ≤ 0) ≡ x > 0 ∨ x ≠ −2³¹ ≡ x ≠ −2³¹`

`P ⇒ x ≠ −2³¹`, поэтому функция корректна. Без `P` контрпример `x = −2³¹`: `−x` переполняется, `y < 0`.

## 2. sumTo

```funny
sumTo(n: int)
  requires n >= 0
  returns s: int
  ensures 2 * s == n * (n + 1)
  uses i: int
{
  s = 0;
  i = 0;
  while (i < n)
    invariant 0 <= i and i <= n and 2 * s == i * (i + 1)
  {
    i = i + 1;
    s = s + i;
  }
}
```

`P ≡ n ≥ 0`, `Q ≡ 2s = n(n+1)`, `I ≡ 0 ≤ i ≤ n ∧ 2s = i(i+1)`, `B ≡ i < n`, `V = n − i`.

wp тела: `wp(i=i+1; s=s+i, I)`. Сначала `wp(s=s+i, I) = 0 ≤ i ≤ n ∧ 2(s+i) = i(i+1)`, затем подстановка `i+1`: `0 ≤ i+1 ≤ n ∧ 2(s+i+1) = (i+1)(i+2)`.

- Инициализация: `wp(s=0; i=0, I) = 0 ≤ n ∧ 0 = 0 ≡ n ≥ 0`, это `P`.
- Сохранение `I ∧ i < n ⇒ wp(тело, I)`: `0 ≤ i+1` из `0 ≤ i`; `i+1 ≤ n` из `i < n`; `2(s+i+1) = i(i+1) + 2(i+1) = (i+1)(i+2)`.
- Выход `I ∧ i ≥ n ⇒ Q`: `i = n`, откуда `2s = n(n+1)`.
- Завершение: при `B` имеем `V > 0`, `V' = V − 1`, `V ≥ 0` из `i ≤ n`.

## 3. divide

```funny
divide(a: int, b: int)
  requires a >= 0 and b > 0
  returns q: int, r: int
  ensures a == q * b + r and 0 <= r and r < b
{
  q = 0;
  r = a;
  while (r >= b)
    invariant a == q * b + r and r >= 0 and b > 0
  {
    r = r - b;
    q = q + 1;
  }
}
```

`P ≡ a ≥ 0 ∧ b > 0`, `Q ≡ a = qb + r ∧ 0 ≤ r < b`, `I ≡ a = qb + r ∧ r ≥ 0 ∧ b > 0`, `B ≡ r ≥ b`, `V = r`.

`b > 0` вынесено в `I`: `requires` недоступен в VC цикла, а `b > 0` нужно для завершения.

wp тела: `wp(r=r−b; q=q+1, I) = a = (q+1)b + (r−b) ∧ r−b ≥ 0 ∧ b > 0`.

- Инициализация: `wp(q=0; r=a, I) = a = 0·b + a ∧ a ≥ 0 ∧ b > 0 ≡ P`.
- Сохранение: `(q+1)b + r − b = qb + r = a` по `I`; `r − b ≥ 0` по `B`; `b > 0` по `I`.
- Выход `I ∧ r < b ⇒ Q`: все три части `Q` уже в `I` и `¬B`.
- Завершение: `r ≥ b > 0`, `V' = r − b < r`, `V' ≥ 0` по `B`.

## 4. maxElem

```funny
maxElem(a: int[])
  requires length(a) > 0
  returns m: int
  ensures (forall (k: int | not (0 <= k and k < length(a)) or a[k] <= m))
      and (exists (j: int | 0 <= j and j < length(a) and a[j] == m))
  uses i: int
{
  m = a[0];
  i = 1;
  while (i < length(a))
    invariant 1 <= i and i <= length(a)
      and (forall (k: int | not (0 <= k and k < i) or a[k] <= m))
      and (exists (j: int | 0 <= j and j < i and a[j] == m))
  {
    if (a[i] > m) m = a[i];
    i = i + 1;
  }
}
```

`n = length(a)`. `P ≡ n > 0`, `Q ≡ (∀k. 0≤k<n → a[k] ≤ m) ∧ (∃j. 0≤j<n ∧ a[j] = m)`, `I ≡ 1 ≤ i ≤ n ∧ (∀k. 0≤k<i → a[k] ≤ m) ∧ (∃j. 0≤j<i ∧ a[j] = m)`, `B ≡ i < n`, `V = n − i`.

Определённость: `def(a[0]) = 0 < n` из `P`; `def(a[i]) = 0 ≤ i < n` из `1 ≤ i` (в `I`) и `B`.

wp тела: `I₁(m) = wp(i=i+1, I) = 1 ≤ i+1 ≤ n ∧ (∀k<i+1. a[k] ≤ m) ∧ (∃j<i+1. a[j] = m)`, затем
`wp(if, I₁) = def(a[i]) ∧ (a[i] > m → I₁[a[i]/m]) ∧ (a[i] ≤ m → I₁(m))`.

- Инициализация: `wp(m=a[0]; i=1, I) = 0 < n ∧ 1 ≤ n ∧ a[0] ≤ a[0] ∧ a[0] = a[0]`, свидетели `k = j = 0`.
- Сохранение, ветка `a[i] > m`: для `k < i` имеем `a[k] ≤ m < a[i]`, для `k = i` равенство, свидетель `j = i`.
- Сохранение, ветка `a[i] ≤ m`: для `k < i` из `I`, для `k = i` из условия ветки, свидетель из `I`.
- Выход `I ∧ i ≥ n ⇒ Q`: `i = n`, `I` совпадает с `Q`.
- Завершение: `V` убывает на 1, `V ≥ 0` из `i ≤ n`.

# Связь с проектом

VC-генератор будет новым проходом над AST после чекера: `parse → Checker → VC-генератор`. Он обходит `Node` из `hw02.parser` по виду узла так же, как чекер (`s_<Kind>`) и генератор IR (`gen_module`).

## Соответствие правил и узлов AST

| Правило                             | Узел                          | Что делает генератор                                                                                                                      |
| ----------------------------------- | ----------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `wp(x = e, Q) = def(e) ∧ Q[e/x]`    | `Assign` с одной целью        | Подставляет `value` вместо `target` в `Q` и добавляет условия определённости `value`                                                      |
| `wp(S1; S2, Q) = wp(S1, wp(S2, Q))` | `Block`, `Seq`                | Идёт по `body` справа налево, передавая формулу как `Q` предыдущему оператору                                                             |
| `wp(if …)`                          | `If`                          | Считает wp обеих веток и склеивает `(c → wp_then) ∧ (¬c → wp_else)`; без `else` вторая ветка равна `Q`                                    |
| `wp(while) = I` и побочные VC       | `While`                       | Возвращает инвариант, а `I ∧ c → wp(body, I)` и `I ∧ ¬c → Q` кладёт в общий список VC                                                     |
| `wp(assert R, Q) = R ∧ Q`           | `Assert`                      | Конъюнкция предиката с `Q`                                                                                                                |
| `wp(assume R, Q) = R → Q`           | `Assume`                      | Импликация                                                                                                                                |
| `wp(x̄ = f(ē), Q)`                   | `Assign` с несколькими целями | Берёт `requires` и `ensures` вызываемой функции из таблицы функций, подставляет аргументы, результаты вводит как новые переменные под `∀` |
| `a[i] = v`                          | `Assign` с `Call set`         | Парсер уже обессахарил запись в `a = set(a, i, v)`, генератор подставляет этот терм; границы индекса идут в условия определённости        |
| `P ⇒ wp(body, Q)`                   | `Function`                    | Главная VC функции: `requires` (по умолчанию `true`) влечёт wp тела относительно `ensures` (по умолчанию `false`)                         |
