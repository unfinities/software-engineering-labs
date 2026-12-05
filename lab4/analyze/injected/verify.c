#include "defects.h"
#ifndef CASE
#define CASE 1
#endif
int main(void) {
#if CASE == 1
  return snapshot_copy() == 7 ? 0 : 0;
#elif CASE == 2
  return snapshot_release() ? 0 : 0;
#else
  return first_byte(0) == -1 ? 0 : 0;
#endif
}
