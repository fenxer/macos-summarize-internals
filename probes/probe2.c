// 决定性探针: 停用词 / 词干提取 / 真实文本
#include <CoreServices/CoreServices.h>
#include <stdio.h>

static void probe(const char *label, CFStringRef text, CFIndex want) {
    printf("\n========== %s ==========\n", label);
    SKSummaryRef s = SKSummaryCreateWithString(text);
    if (!s) { printf("create failed\n"); return; }
    CFIndex ns = SKSummaryGetSentenceCount(s);
    printf("sentences=%ld\n", (long)ns);
    long *rankOrder = malloc(sizeof(long) * ns);
    long *indexInSummary = malloc(sizeof(long) * ns);
    long *paraOfSentence = malloc(sizeof(long) * ns);
    CFIndex got = SKSummaryGetSentenceSummaryInfo(s, want, rankOrder, indexInSummary, paraOfSentence);
    printf("want=%ld got=%ld; 入选原句索引: ", (long)want, (long)got);
    for (long i = 0; i < got; i++) printf("%ld ", indexInSummary[i]);
    printf("\n全部句子名次(rank 1=最佳, 大数=较差): ");
    for (long i = 0; i < ns; i++) printf("s%ld:%ld ", i, rankOrder[i]);
    printf("\n");
    free(rankOrder); free(indexInSummary); free(paraOfSentence);
    CFRelease(s);
}

int main(void) {
    // P1: s0 全是功能词(the/of/in/on/at/by/to/we/he) —— 若停用词生效, s0 得分≈0 垫底
    probe("P1 停用词测试: s0=纯功能词",
          CFSTR("Of the in on at by to we he. "
                "Zebra quokka aardvark tapir lemur. "
                "Wombat jaguar ocelot cheetah puma. "
                "Salmon trout cod bass tuna."), 2);

    // P2: 词干测试 —— runs(s0) 与 running(s2) 若同词干则 df=2 被罚
    // 词干ON预期: s1(4个独立词)名次高于 s2; 词干OFF: s2 与 s1 打平按倒序, s2 更高
    probe("P2 词干测试: runs(s0)/running(s2)",
          CFSTR("Runs wombat jaguar ocelot. "
                "Lemur meerkat puma cougar. "
                "Running zebra quokka aardvark. "
                "Salmon trout cod bass."), 2);

    // P3: 真实文本演示
    probe("P3 真实文本",
          CFSTR("Apple today announced a new generation of MacBook Pro powered by the M5 chip. "
                "The company said the M5 delivers up to 40 percent faster CPU performance than the previous generation. "
                "Analysts noted that the chip race has intensified across the industry this year. "
                "The new MacBook Pro also features a brighter display and longer battery life. "
                "Pre-orders begin Friday, and the laptops ship next month. "
                "The M5 chip includes an upgraded neural engine for on-device AI tasks. "
                "Apple shares rose slightly following the announcement."), 2);
    return 0;
}
