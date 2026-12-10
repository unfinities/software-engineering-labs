#ifndef LAB4_DEFECTS_H
#define LAB4_DEFECTS_H

/* Isolated business rules for the before/after analysis samples. */
static unsigned loyalty_points(unsigned whole_yuan) {
#ifdef BROKEN
  if (whole_yuan >= 10 && whole_yuan < 10) return 2;
#else
  if (whole_yuan >= 10) return 2;
#endif
  return 1;
}

static unsigned in_stock(unsigned remaining) {
  if (remaining == 0) {
    return 0;
  } else {
#ifdef BROKEN
    return 0;
#else
    return 1;
#endif
  }
}

static unsigned discounted_price(unsigned cents) {
#ifdef BROKEN
  return cents - (cents / 100) * 10;
#else
  return cents - cents / 10;
#endif
}

#endif
