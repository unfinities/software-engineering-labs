// Deliberately defective teaching fixtures. NEVER linked into CampusMarket.
#ifndef LAB4_DEFECTS_H_
#define LAB4_DEFECTS_H_
#include <stdlib.h>
static inline int snapshot_copy(void) {
  int *p = (int *)malloc(sizeof(int));
  if (!p) return 0;
  *p = 7;
  int value = *p;
#ifndef BROKEN
  free(p);
#endif
  return value;
}
static inline int snapshot_release(void) {
  int *p = (int *)malloc(sizeof(int));
  if (!p) return 0;
  free(p);
#ifdef BROKEN
  free(p);
#endif
  return 1;
}
static inline int first_byte(const unsigned char *p) {
#ifndef BROKEN
  if (!p) return -1;
#endif
  return *p;
}
#endif
