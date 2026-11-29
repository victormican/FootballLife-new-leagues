/* =========================================================================
 * INTEGRACIÓN MAESTRA SUDAMÉRICA (Brasil + Colombia + Ecuador/Bolivia/Uruguay)
 * ========================================================================= */
#define CP_BR_BASE       250
#define CP_COL_BASE      260
#define CP_COL_B_BASE    270   /* NUEVO: Colombia Categoría B */
#define CP_CONMEBOL_BASE 300

#include "brasil_engine.h"
#include "colombia_primera_c_engine.h"
#include "col_b_engine.h"              /* NUEVO */
#include "conmebol_ecu_bol_uru.h"

/* -------------------------------------------------------------------------
 * 1. BUCLE DIARIO UNIFICADO
 * ------------------------------------------------------------------------- */
static void south_america_daily_tick(void)
{
  brasil_tick();
  colombia_tick();
  col_b_tick();                        /* NUEVO */
  conmebol_tick();
}

/* -------------------------------------------------------------------------
 * 2. HOOK UNIFICADO DE ASCENSOS
 * ------------------------------------------------------------------------- */
__declspec(dllexport) int fl26_swiss_promoted_all(uint32_t reg, uint32_t* out, int cap)
{
  int n = 0;
  n = fl26_swiss_promoted(reg, out, cap);
  if (n > 0) return n;
  n = fl26_col_promoted(reg, out, cap);
  if (n > 0) return n;
  n = fl26_col_b_sem_promoted(reg, out, cap);   /* NUEVO */
  if (n > 0) return n;
  return 0;
}

__declspec(dllexport) int fl26_swiss_relegated_all(uint32_t reg, uint32_t* out, int cap)
{
  int year = orc_cal_year();
  if (!out || year < 0) return 0;
  if (g_ecu.on && (reg == g_ecu.base_reg || reg == g_ecu.hex2_reg)) {
    int n = ecu_relegated(year, out, cap);
    if (n > 0) return n;
  }
  if (g_bol.on && reg == g_bol.league_reg) {
    int n = bol_relegated(year, out, cap);
    if (n > 0) return n;
  }
  return 0;
}