// P6: 受控文本,供 lldb 在 VectorScorer::Score 中断检查
#include <CoreServices/CoreServices.h>
#include <stdio.h>
int main(void) {
    // N=3; alpha df=2 qtf=2; beta/gamma/delta df=1 qtf=1
    SKSummaryRef s = SKSummaryCreateWithString(CFSTR("Alpha beta. Alpha gamma. Delta epsilon zeta."));
    long ro[8], is[8], ps[8];
    SKSummaryGetSentenceSummaryInfo(s, 3, ro, is, ps);
    printf("ranks: %ld %ld %ld\n", ro[0], ro[1], ro[2]);
    CFRelease(s);
    return 0;
}
