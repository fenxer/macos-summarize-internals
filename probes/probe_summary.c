// 探测 macOS SearchKit SKSummary 摘要算法行为
#include <CoreServices/CoreServices.h>
#include <stdio.h>

static void probe(const char *label, CFStringRef text) {
    printf("\n========== %s ==========\n", label);
    SKSummaryRef s = SKSummaryCreateWithString(text);
    if (!s) { printf("create failed\n"); return; }
    CFIndex ns = SKSummaryGetSentenceCount(s);
    CFIndex np = SKSummaryGetParagraphCount(s);
    printf("sentences=%ld paragraphs=%ld\n", (long)ns, (long)np);

    CFIndex want = ns < 10 ? ns : 10;
    // rankOrder: 每个原始句子在摘要中的名次; indexInSummary: 摘要中第 i 句对应原句索引
    long *rankOrder = malloc(sizeof(long) * ns);
    long *indexInSummary = malloc(sizeof(long) * ns);
    long *paraOfSentence = malloc(sizeof(long) * ns);
    CFIndex got = SKSummaryGetSentenceSummaryInfo(s, want, rankOrder, indexInSummary, paraOfSentence);
    printf("sentence summary (want=%ld -> got=%ld):\n", (long)want, (long)got);
    for (long i = 0; i < got; i++) {
        printf("  summary#%ld <- orig sentence #%ld (para %ld)\n", i, indexInSummary[i], paraOfSentence[i]);
    }
    printf("rank order of all sentences (orig# -> rank, -1=落选):\n  ");
    for (long i = 0; i < ns; i++) printf("%ld:%ld ", i, rankOrder[i]);
    printf("\n");

    CFStringRef sum = SKSummaryCopySentenceSummaryString(s, want);
    if (sum) {
        char buf[2048];
        CFStringGetCString(sum, buf, sizeof(buf), kCFStringEncodingUTF8);
        printf("summary text: %s\n", buf);
        CFRelease(sum);
    }
    free(rankOrder); free(indexInSummary); free(paraOfSentence);
    CFRelease(s);
}

int main(void) {
    // 实验1: 10句，单词基本不重复，只有 "apple" 在第5句出现3次 -> 测词频是否主导排名
    CFStringRef t1 = CFSTR(
        "The river flows quietly through the valley. "
        "Birds sing softly at dawn every morning. "
        "Mountains stand tall against the horizon. "
        "A gentle breeze moves the tall grass. "
        "Apple apple apple. "
        "Children play games near the old bridge. "
        "Stars appear slowly in the night sky. "
        "Farmers harvest crops during the autumn season. "
        "Waves crash loudly on the rocky shore. "
        "Snow covers the quiet village completely.");
    probe("E1: 第4句(索引4)含3个重复词 apple", t1);

    // 实验2: 所有句子词汇完全不重复、长度相近 -> 测位置/长度启发
    CFStringRef t2 = CFSTR(
        "Cats sleep sixteen hours daily. "
        "Rockets require enormous fuel reserves. "
        "Violins produce remarkably warm tones. "
        "Deserts expand through gradual erosion. "
        "Bees communicate using complex dances. "
        "Glaciers carve valleys over millennia. "
        "Spiders weave intricate silk patterns. "
        "Volcanoes reshape entire island chains.");
    probe("E2: 词汇互不重复,观察默认排名(位置启发)", t2);

    // 实验3: 长短句对比 —— 长句含更多词,测长度是否加分
    CFStringRef t3 = CFSTR(
        "Dogs bark. "
        "The international committee on climate policy negotiated a comprehensive agreement after weeks of intensive debate among delegates. "
        "Fish swim. "
        "Birds fly. "
        "Clouds drift.");
    probe("E3: 单长句 vs 四个短句", t3);

    // 实验4: 段落模式
    SKSummaryRef s4 = SKSummaryCreateWithString(CFSTR(
        "Apples are red and sweet fruits. Apple trees bloom in spring. Many orchards grow apples commercially.\n\n"
        "Quantum mechanics describes subatomic particles. Wave functions encode probability distributions. Measurement collapses the quantum state.\n\n"
        "Jazz emerged in New Orleans. Improvisation defines the jazz tradition. Louis Armstrong revolutionized trumpet playing."));
    printf("\n========== E4: 3段x3句, 段落模式 ==========\n");
    long pr[3], pi[3];
    CFIndex pg = SKSummaryGetParagraphSummaryInfo(s4, 2, pr, pi);
    printf("paragraph summary (want 2 -> got %ld): ", (long)pg);
    for (long i = 0; i < pg; i++) printf("summary#%ld<-para%ld ", i, pi[i]);
    printf("\npara ranks: 0:%ld 1:%ld 2:%ld\n", pr[0], pr[1], pr[2]);
    CFStringRef ps = SKSummaryCopyParagraphSummaryString(s4, 1);
    char b2[1024]; CFStringGetCString(ps, b2, sizeof(b2), kCFStringEncodingUTF8);
    printf("1-paragraph summary: %s\n", b2);
    CFRelease(ps); CFRelease(s4);
    return 0;
}
