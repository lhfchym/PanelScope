#include <QTest>
#include <QGuiApplication>
#include <QQuickView>
#include <QQuickItem>
#include <QTimer>
#include <QQmlContext>
#include <QQmlEngine>
#include <QFileInfo>
#include <QImage>
int main(int argc,char **argv) {
    QGuiApplication app(argc,argv);
    QQuickView view;
    if (QString(argv[2]).startsWith("trend") || QString(argv[2]).startsWith("meter"))
        view.setColor(QColor("#e6e6e6"));
    view.rootContext()->setContextProperty("testMode",QString(argv[2]));
    view.setSource(QUrl::fromLocalFile(QFileInfo(argv[1]).absoluteFilePath()));
    if (view.status()!=QQuickView::Ready) return 1;
    view.show();
    if (QString(argv[2])=="compact") {
        QTimer::singleShot(300,[&]{
            auto *root=view.rootObject();
            auto click=[&](int x, Qt::MouseButton button=Qt::LeftButton) {
                QTest::mouseClick(&view,button,Qt::NoModifier,QPoint(x,15));
            };
            click(15);
            if (!root->property("ringOpen").toBool()) qFatal("ring open");
            click(15);
            if (root->property("ringOpen").toBool()) qFatal("ring close");
            click(90);
            if (root->property("direction").toInt()!=0) qFatal("download sort");
            click(240);
            if (root->property("direction").toInt()!=1) qFatal("upload sort");
            click(15,Qt::MiddleButton);
            click(240,Qt::MiddleButton);
            if (root->property("launches").toInt()!=2) qFatal("middle click");
            root->setProperty("stacked",true);
            QTest::qWait(50);
            click(65);
            if (!root->property("ringOpen").toBool()) qFatal("CPU temperature readout click");
            click(20);
            if (root->property("ringOpen").toBool()) qFatal("CPU chart click");
            click(65,Qt::MiddleButton);
            if (root->property("launches").toInt()!=3) qFatal("CPU chart middle click");
            root->setProperty("direction",-1);
            QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,QPoint(130,7));
            if (root->property("direction").toInt()!=1) qFatal("top row upload sort");
            QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,QPoint(130,23));
            if (root->property("direction").toInt()!=0) qFatal("bottom row download sort");
            root->setProperty("stacked",false);
            qInfo("Compact ring, CPU chart and network controls passed");
        });
    }
    if (QString(argv[2])=="meters") {
        QTimer::singleShot(250,[&]{
            auto *root=view.rootObject();
            if (view.size()!=QSize(32,30)) qFatal("expected two compact meters");
            auto checkMarkers = [&](int cpuY, int ramY) {
                const auto image = view.grabWindow();
                for (int x=0; x<32; ++x) {
                    for (int y=0; y<30; ++y) {
                        const QColor c=image.pixelColor(x,y);
                        const bool marker=c.red()-c.blue()>80;
                        const bool expected=x%16>=1 && x%16<=14 && y==(x<16 ? cpuY : ramY);
                        if (marker!=expected) qFatal("incorrect marker at %d,%d",x,y);
                    }
                }
            };
            checkMarkers(14,17);
            QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,QPoint(1,15));
            if (root->property("opened").toString()!="cpu") qFatal("CPU meter click");
            QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,QPoint(30,15));
            if (root->property("opened").toString()!="ram") qFatal("memory meter click");
            QTest::mouseClick(&view,Qt::MiddleButton,Qt::NoModifier,QPoint(21,15));
            if (root->property("launches").toInt()!=1) qFatal("meter middle click");
            root->setProperty("cpu",0);
            root->setProperty("ram",100);
            QTest::qWait(70);
            checkMarkers(28,1);
            const auto full = view.grabWindow();
            if (full.pixelColor(8,15).lightness() <= full.pixelColor(24,15).lightness())
                qFatal("meter fill direction");
            root->setProperty("cpu",-1);
            QTest::qWait(70);
            checkMarkers(-1,1);
            root->setProperty("cpu",52);
            root->setProperty("ram",41);
            qInfo("Independent usage meters, limits, missing data and clicks passed");
        });
    }
    if (QString(argv[2])=="trend") {
        QTimer::singleShot(400,[&]{
            auto *root=view.rootObject();
            auto checkText=[&](const char *name,const QString &text) {
                auto *label=root->findChild<QQuickItem *>(name);
                if (!label || label->property("text").toString()!=text ||
                    label->x()!=48 || label->width()!=40 ||
                    label->property("contentWidth").toReal()>38 ||
                    label->property("truncated").toBool() || view.size()!=QSize(88,30))
                    qFatal("GPU readout sizing or value: %s",name);
            };
            checkText("coreReadout","0%");
            checkText("vramReadout","0.0G");
            QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,QPoint(1,1));
            if (!root->property("expanded").toBool()) qFatal("GPU open");
            QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,QPoint(84,26));
            if (root->property("expanded").toBool()) qFatal("GPU close");
            QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,QPoint(65,6));
            if (!root->property("expanded").toBool()) qFatal("GPU readout click");
            QTest::mouseClick(&view,Qt::MiddleButton,Qt::NoModifier,QPoint(68,21));
            if (root->property("launches").toInt()!=1) qFatal("GPU middle click");
            auto peak=[](const QImage &im) {
                int peakX=-1, blue=0, brown=0;
                for (int y=0; y<im.height(); ++y) {
                    for (int x=0; x<48; ++x) {
                        QColor c=im.pixelColor(x,y);
                        if(c.blue()-c.red()>35) {
                            ++blue;
                            if (peakX<0) peakX=x;
                        }
                        if(c.red()-c.blue()>35) ++brown;
                    }
                }
                if (blue<35 || brown<35) qFatal("missing trend series");
                return peakX;
            };
            int start=peak(view.grabWindow());
            QMetaObject::invokeMethod(root,"advance");
            QTest::qWait(150);
            checkText("coreReadout","100%");
            checkText("vramReadout","15.6G");
            int end=peak(view.grabWindow());
            if (end>=start || start-end>3) qFatal("wrong scrolling direction or stride");
            qInfo("GPU chart, 88x30 layout, 0-100%% readouts, scrolling and clicks passed");
        });
    }
    if (QString(argv[2])=="trend-live") {
        QTimer::singleShot(2400,[&]{
            if (view.rootObject()->property("samples").toInt()<3) qFatal("GPU polling stalled");
        });
    }
    if (QString(argv[2])=="net" || QString(argv[2])=="gpu") {
        QTimer::singleShot(2000,[&]{
            QObject *root = view.rootObject();
            auto click = [&](int x,int y) {
                QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,QPoint(x,y));
            };
            int rh = root->property("rh").toInt();
            int top = 7+2*rh+6+46+rh-2;
            click(view.width()-40,top+rh/2);
            if (!root->property("upload").toBool()) qFatal("secondary sort failed");
            click(view.width()-130,top+rh/2);
            if (root->property("upload").toBool()) qFatal("primary sort failed");
            if (QString(argv[2])=="gpu") {
                int y=view.height()-rh/2-7;
                click(70,y);
                if (!root->property("extra").toBool()) qFatal("engine display failed");
                QTest::mouseMove(&view,QPoint(12,15));
                qInfo("GPU/VRAM sorting and engine controls passed");
                return;
            }
            for (int i=1;i<=3;i++) {
                click(80,view.height()-rh*3/2-10);
                if (root->property("period").toInt()!=i%3) qFatal("period change failed");
            }
            int y=view.height()-rh/2-7;
            click(70,y);
            if (!root->property("extra").toBool()) qFatal("virtual devices failed");
            click(70,y);
            if (root->property("extra").toBool()) qFatal("collapse failed");
            QTest::mouseMove(&view,QPoint(12,15));
            qInfo("Sorting, period and virtual network controls passed");
        });
    }
    QTimer::singleShot(atoi(argv[3]),[&]{
        if (argc>4) view.grabWindow().save(argv[4]);
        app.quit();
    });
    return app.exec();
}
