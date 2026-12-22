// SPDX-FileCopyrightText: 2026 PanelScope contributors
// SPDX-License-Identifier: GPL-3.0-or-later

#include <QTest>
#include <QGuiApplication>
#include <QQuickView>
#include <QQuickItem>
#include <QTimer>
#include <QQmlContext>
#include <QQmlEngine>
#include <QFileInfo>
#include <QImage>
#include <QLibrary>

// Repeater delegates live in the visual tree, not the QObject ownership tree.
static QQuickItem *visualChild(QQuickItem *parent, const QString &name) {
    for (auto *item:parent->childItems()) {
        if (item->objectName()==name) return item;
        if (auto *child=visualChild(item,name)) return child;
    }
    return nullptr;
}

int main(int argc,char **argv) {
    QGuiApplication app(argc,argv);
    // Keep KI18n's language watcher on the GUI thread, as in tools/preview.py.
    QLibrary ki18n("KF6I18nQml", 6);
    ki18n.load();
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
            auto checkLevels = [&](int cpu, int ram) {
                const auto image = view.grabWindow();
                for (int x=0; x<32; ++x) {
                    for (int y=0; y<30; ++y) {
                        const QColor c=image.pixelColor(x,y);
                        if (c.red()-c.blue()>50) qFatal("unexpected red line");
                        const bool filled=c.blue()-c.red()>35;
                        const bool expected=x%16>=3 && x%16<=12 && y<28 && y>=28-(x<16 ? cpu : ram);
                        if (filled!=expected) qFatal("incorrect fill at %d,%d",x,y);
                    }
                }
            };
            checkLevels(14,11);
            QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,QPoint(1,15));
            if (root->property("opened").toString()!="cpu") qFatal("CPU meter click");
            QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,QPoint(30,15));
            if (root->property("opened").toString()!="ram") qFatal("memory meter click");
            QTest::mouseClick(&view,Qt::MiddleButton,Qt::NoModifier,QPoint(21,15));
            if (root->property("launches").toInt()!=1) qFatal("meter middle click");
            root->setProperty("cpu",0);
            root->setProperty("ram",100);
            QTest::qWait(70);
            checkLevels(0,26);
            const auto full = view.grabWindow();
            if (full.pixelColor(8,15).lightness() <= full.pixelColor(24,15).lightness())
                qFatal("meter fill direction");
            root->setProperty("cpu",-1);
            QTest::qWait(70);
            checkLevels(0,26);
            auto *cpu=root->findChild<QQuickItem *>("meterCpu");
            cpu->setProperty("alertColors",true);
            for (const auto level : {79,80,95}) {
                root->setProperty("cpu",level);
                auto ink=cpu->property("accent").value<QColor>();
                if (ink!=QColor(level<80 ? "#4464ac" : level<95 ? "#be681b" : "#bc3531"))
                    qFatal("alert boundary");
            }
            root->setProperty("cpu",52);
            root->setProperty("ram",41);
            qInfo("Independent usage meters, limits, missing data and clicks passed");
        });
    }
    if (QString(argv[2])=="readouts") {
        QTimer::singleShot(300,[&]{
            auto *root=view.rootObject();
            for (int layout=0; layout<4; ++layout) {
                for (int col=0; col<4; ++col) {
                    auto name=QString("system-%1-%2").arg(layout).arg(col);
                    auto *face=visualChild(root,name);
                    if (!face) qFatal("missing face");
                    auto *main=face->findChild<QQuickItem *>("mainReading");
                    auto *extra=face->findChild<QQuickItem *>("extraReading");
                    if (!main || !extra || main->isVisible()!=(layout!=0) ||
                        extra->isVisible()!=(layout>=2)) qFatal("wrong reading count");
                    const bool cpu=col%2==0;
                    if (layout>0 && main->property("text").toString()!=(cpu?"38%":"54%"))
                        qFatal("main value");
                    if (layout==2 && extra->property("text").toString()!=(cpu?"CPU":"内存"))
                        qFatal("name missing");
                    if (layout==3 && extra->property("text").toString()!=(cpu?"61°C":"17.3G"))
                        qFatal("secondary reading");
                    const int width=face->width();
                    const QPoint pos=face->mapToScene(QPointF(width-3,14)).toPoint();
                    QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,pos);
                    QTest::mouseClick(&view,Qt::MiddleButton,Qt::NoModifier,pos);
                    root->setProperty("load",100);
                    if (face->width()!=width || (cpu && layout && main->property("text").toString()!="100%"))
                        qFatal("unstable width or percent");
                    root->setProperty("load",38);
                }
            }
            if (root->property("opens").toInt()!=16 || root->property("launches").toInt()!=16)
                qFatal("readout click area");
            qInfo("Four layouts on both graphs for CPU and memory passed");
        });
    }
    if (QString(argv[2])=="gpu-readouts") {
        QTimer::singleShot(300,[&]{
            auto *root=view.rootObject();
            const char *values[]={"47%","65°C","84%","96%"};
            const char *names[]={"GPU","温度","GPU","显存"};
            const char *secondary[]={"9.3G","143 W","58%","47%"};
            for (int layout=0;layout<4;++layout) {
                for (int col=0;col<4;++col) {
                    auto *face=visualChild(root,QString("gpu-%1-%2").arg(layout).arg(col));
                    if (!face) qFatal("missing GPU face");
                    auto *main=visualChild(face,"mainReading");
                    auto *extra=visualChild(face,"extraReading");
                    if (!main || !extra || main->isVisible()!=(layout>0) || extra->isVisible()!=(layout>=2))
                        qFatal("GPU layout visibility");
                    if ((layout==0 && face->width()!=48) ||
                        (layout>0 && main->property("text").toString()!=values[col]) ||
                        (layout==2 && extra->property("text").toString()!=names[col]) ||
                        (layout==3 && extra->property("text").toString()!=secondary[col]))
                        qFatal("wrong GPU reading in layout %d column %d",layout,col);
                    const QPoint pos=face->mapToScene(QPointF(face->width()-3,14)).toPoint();
                    QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,pos);
                    QTest::mouseClick(&view,Qt::MiddleButton,Qt::NoModifier,pos);
                }
            }
            if (root->property("opens").toInt()!=16 || root->property("launches").toInt()!=16)
                qFatal("GPU readout click area");
            auto check=[&](int col,const char *core,const char *vram) {
                auto *face=visualChild(root,QString("gpu-3-%1").arg(col));
                if (face->property("coreAccent").value<QColor>()!=QColor(core) ||
                    face->property("vramAccent").value<QColor>()!=QColor(vram))
                    qFatal("GPU alert colors, column %d",col);
            };
            check(2,"#be681b","#89501d");
            check(3,"#4464ac","#bc3531");
            root->setProperty("load",100);
            root->setProperty("memory",80);
            check(0,"#4464ac","#89501d");
            check(2,"#be681b","#be681b");
            check(3,"#bc3531","#bc3531");
            root->setProperty("memory",-1);
            check(2,"#be681b","#89501d");
            if (visualChild(visualChild(root,"gpu-3-2"),"extraReading")->property("text").toString()!="—")
                qFatal("missing VRAM reading");
            root->setProperty("load",47);
            root->setProperty("memory",58);
            auto *dual=visualChild(root,"gpu-3-0");
            auto *primary=visualChild(dual,"mainReading");
            dual->setProperty("coreColor",QColor("yellow"));
            if (primary->property("color").value<QColor>().greenF()>.45)
                qFatal("bright GPU text on light panel");
            dual->setProperty("foreground",QColor("white"));
            dual->setProperty("coreColor",QColor("black"));
            if (primary->property("color").value<QColor>().lightnessF()<.65)
                qFatal("dark GPU text on dark panel");
            dual->setProperty("coreColor",QColor("#4464ac"));
            dual->setProperty("foreground",QColor("#171c25"));
            qInfo("GPU layouts, click areas, independent core and VRAM alerts passed");
        });
    }
    if (QString(argv[2])=="panel") {
        QTimer::singleShot(280,[&]{
            auto *root=view.rootObject();
            for (int y : {52,118,178})
                QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,QPoint(14,y));
            if (root->property("opened").toInt()!=3) qFatal("vertical readout click");
            for (int i=0;i<2;++i) {
                QTest::mouseClick(&view,Qt::LeftButton,Qt::NoModifier,QPoint(14,214+48*i));
                if (root->property("direction").toInt()!=i) qFatal("vertical network direction");
            }
            qInfo("Panel geometry and vertical clicks passed at DPR %.2f",view.devicePixelRatio());
        });
    }
    if (QString(argv[2])=="trend") {
        QTimer::singleShot(400,[&]{
            auto *root=view.rootObject();
            auto checkText=[&](const char *name,const QString &text) {
                auto *label=root->findChild<QQuickItem *>(name);
                if (!label || label->property("text").toString()!=text ||
                    label->mapToScene(QPointF(0,0)).x()!=48 || label->width()!=40 ||
                    label->property("contentWidth").toReal()>38 ||
                    label->property("truncated").toBool() || view.size()!=QSize(88,30))
                    qFatal("GPU readout sizing or value: %s",name);
            };
            checkText("mainReading","0%");
            checkText("extraReading","0.0G");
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
            checkText("mainReading","100%");
            checkText("extraReading","15.6G");
            int end=peak(view.grabWindow());
            if (end>=start || start-end>3) qFatal("wrong scrolling direction or stride");
            QMetaObject::invokeMethod(root,"sharedSample");
            QTest::qWait(50);
            checkText("mainReading","≈100%");
            checkText("extraReading","1023M");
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
