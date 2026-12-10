#include "defects.h"

extern unsigned nondet_uint(void);
extern void __ESBMC_assume(_Bool);
extern void __ESBMC_assert(_Bool, const char*);

int main(void) {
  unsigned value = nondet_uint();
  __ESBMC_assume(value <= 10000);
#if CASE == 1
  __ESBMC_assert(loyalty_points(value) == (value < 10 ? 1U : 2U), "B01 loyalty threshold");
#elif CASE == 2
  __ESBMC_assert(in_stock(value) == (value > 0), "B02 positive stock is available");
#elif CASE == 3
  /* Payable cents are ceil(90% of the price). */
  __ESBMC_assert(discounted_price(value) == (9 * value + 9) / 10, "B03 discount calculated in cents");
#else
#error Expected CASE 1, 2, or 3.
#endif
  return 0;
}
