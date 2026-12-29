function bitfig_plot(projectDir)
% BITFIG_PLOT 读取同一工程中的 config.json、style.json 和 data.csv。
%   addpath('matlab'); bitfig_plot(pwd)
%   CSV 的第一列为共用横轴，后续按子图、再按系列排列。第一行保留表头。
%   panels/panel-01.pdf 等文件只含图形与坐标，多个系列另存 legend.pdf。
%   同时生成 300 dpi PNG，按论文版式添加图题、子图序号和共享图例。

if nargin == 0
    projectDir = fileparts(fileparts(mfilename('fullpath')));
end
projectDir = char(projectDir);
cfg = jsondecode(fileread(fullfile(projectDir,'config.json'),'Encoding','UTF-8'));
sty = jsondecode(fileread(fullfile(projectDir,'style.json'),'Encoding','UTF-8'));
data = readmatrix(fullfile(projectDir,'data.csv'),'FileType','text', ...
    'Delimiter',',','NumHeaderLines',1,'Encoding','UTF-8');
n = numel(cfg.titles);
m = numel(cfg.series);
validateattributes([cfg.rows cfg.cols],{'numeric'},{'positive','integer','finite'});
assert(n > 0 && n <= 26 && cfg.rows == ceil(n/cfg.cols) && m >= 1 && m <= 8, ...
    'BITFig:Layout','请核对子图数、行列数和系列数。');
assert(size(data,2) == 1+n*m && size(data,1) >= 2 && all(isfinite(data),'all'), ...
    'BITFig:Data','需要至少两行有限数值及 %d 列（含横轴）。',1+n*m);
checkRange(cfg.xticks,data(:,1),'X');
checkRange(cfg.yticks,data(:,2:end),'Y');

% 每幅子图是独立的原生 MATLAB 画布。编号、子图题和图间距由论文控制。
W = cfg.width_mm;
H = cfg.height_mm;
cellW = (W-(cfg.cols-1)*sty.gap_mm)/cfg.cols;
fontCN = chineseFont();
layout = verticalLayout(cfg,sty,fontCN);
layout.width = cellW-3-layout.left;
assert(layout.width > 2*sty.tick_length*25.4/72 && H > 0,'BITFig:Size', ...
    '刻度与纵轴题排版后画幅过窄或高度无效，请加宽画幅、减少列数或调整单位。');
folder = fullfile(projectDir,'panels');
if ~isfolder(folder), mkdir(folder); end
for p = 1:n
    y = data(:,1+(p-1)*m+(1:m));
    panel(fullfile(folder,sprintf('panel-%02d',p)),cellW,H,data(:,1),y,cfg,sty,fontCN,layout);
end
if m >= 2
    sharedLegend(fullfile(projectDir,'legend'),min(W,32*min(m,4)),9*ceil(m/4),cfg,sty,fontCN);
end
end

function layout = verticalLayout(cfg,sty,fontCN)
% 只需测量一次，同组子图共用全部字形位置。视觉轮廓排除了字体的左右留边。
% MATLAB 自带 JVM 的 AWT 支持亚像素测量，不依赖其他绘图工具。
validateattributes([sty.y_label_gap_mm,sty.y_tick_gap_mm],{'numeric'},{'nonnegative','finite'});
layout.ticks = strrep(compose('%.13g',cfg.yticks(:)),'-',char(8722));
n = numel(layout.ticks);
frc = java.awt.font.FontRenderContext([],true,true);
leftMargin = 0.9;
if isempty(strtrim(cfg.ylabel))
    layout.nameX = 0;
    start = leftMargin;
else
    bounds = glyphs(cfg.ylabel,sty.axis_font,labelFont(cfg.ylabel,fontCN),frc);
    layout.nameX = leftMargin + bounds(3)/2;
    start = leftMargin + bounds(3) + sty.y_label_gap_mm;
end
widths = zeros(n,1);
layout.tickX = cell(n,1);
for k = 1:n
    [bounds,origins] = glyphs(layout.ticks{k},sty.tick_font,'Times New Roman',frc);
    widths(k) = bounds(2)-bounds(1);
    layout.tickX{k} = origins-bounds(2);
end
right = start+max(widths);
for k = 1:n
    layout.tickX{k} = right+layout.tickX{k};
end
layout.left = right + sty.y_tick_gap_mm + sty.axis_width*25.4/144;
end

function [bounds,origins] = glyphs(txt,pt,fontName,frc)
% 放大 100 倍测量轮廓，再换算为毫米，保留原始字号。
font = java.awt.Font(fontName,0,round(pt*100));
run = font.createGlyphVector(frc,java.lang.String(txt));
box = run.getVisualBounds();
scale = 25.4/(72*100);
bounds = scale*[box.getMinX() box.getMaxX() box.getHeight()];
if nargout > 1
    origins = zeros(1,numel(txt));
    for j = 1:numel(txt)
        point = run.getGlyphPosition(j-1);
        origins(j) = scale*point.getX();
    end
end
end

function tick(canvas,x,y,txt,pt)
% 逐字形给定起点，避免 MATLAB 的 PDF 输出把长刻度的字符间距按像素取整。
for j = 1:numel(txt)
    text(canvas,x(j),y,txt(j),'FontName','Times New Roman','FontSize',pt,'Interpreter','none', ...
        'HorizontalAlignment','left','VerticalAlignment','middle','Color','k');
end
end

function panel(path,W,H,x,y,cfg,sty,fontCN,layout)
fig = paper(W,H+14);
cleanup = onCleanup(@() close(fig));
ax = axes(fig,'Units','normalized','Position',[layout.left 11 layout.width H]./[W H+14 W H+14]);
curves = plot(ax,x,y);
bitfig_style(ax,cfg.palette,curves,sty);
set(ax,'XLim',cfg.xticks([1 end]),'YLim',cfg.yticks([1 end]), ...
    'XTick',cfg.xticks,'YTick',cfg.yticks,'TickLabelInterpreter','none');
ax.XAxis.Exponent = 0;
ax.YAxis.Exponent = 0;
ax.XTickLabelRotation = 0;
ax.XTickLabel = compose('%.8g',cfg.xticks);
ax.YTickLabel = {};
% 保留左、下侧刻度，另外两条边封闭轴框。
ax.Box = 'off';
line(ax,cfg.xticks([1 end]),[1 1]*cfg.yticks(end),'Color',ax.XColor,'LineWidth',sty.axis_width);
line(ax,[1 1]*cfg.xticks(end),cfg.yticks([1 end]),'Color',ax.YColor,'LineWidth',sty.axis_width);
canvas = layer(fig,W,H+14);
label(canvas,layout.left+layout.width/2,2.8,cfg.xlabel,sty.axis_font,0,fontCN);
label(canvas,layout.nameX,11+H/2,cfg.ylabel,sty.axis_font,90,fontCN);
tickY = 11 + H*(cfg.yticks-cfg.yticks(1))/(cfg.yticks(end)-cfg.yticks(1));
for k = 1:numel(tickY)
    tick(canvas,layout.tickX{k},tickY(k),layout.ticks{k},sty.tick_font);
end
writeFiles(fig,path);
end

function sharedLegend(path,W,H,cfg,sty,fontCN)
fig = paper(W,H);
cleanup = onCleanup(@() close(fig));
canvas = layer(fig,W,H);
m = numel(cfg.series);
keys = gobjects(m,1);
for k = 1:m
    row = floor((k-1)/4);
    count = min(4,m-4*row);
    cx = W/2 + (mod(k-1,4)-(count-1)/2)*min(32,W/count);
    cy = H - 4.5 - 9*row;
    t = label(canvas,cx,cy,cfg.series{k},sty.tick_font,0,fontCN);
    start = cx-(9.2+t.Extent(3))/2;
    t.Position(1) = start+9.2+t.Extent(3)/2;
    keys(k) = line(canvas,start+[0 4 8],cy*[1 1 1],'MarkerIndices',2);
end
bitfig_style(canvas,cfg.palette,keys,sty);
canvas.Visible = 'off';
writeFiles(fig,path);
end

function fig = paper(W,H)
cm = [W H]/10;
fig = figure('Visible','off','Color','white','Units','centimeters','Position',[1 1 cm], ...
    'PaperUnits','centimeters','PaperSize',cm,'PaperPosition',[0 0 cm]);
end

function canvas = layer(fig,W,H)
canvas = axes(fig,'Units','normalized','Position',[0 0 1 1],'XLim',[0 W], ...
    'YLim',[0 H],'Visible','off','Color','none','NextPlot','add');
end

function font = labelFont(txt,fontCN)
font = 'Times New Roman';
if any(double(txt) > 255), font = fontCN; end
end

function h = label(canvas,x,y,txt,pt,rotation,fontCN)
font = labelFont(txt,fontCN);
h = text(canvas,x,y,txt,'FontName',font,'FontSize',pt,'Interpreter','none', ...
    'HorizontalAlignment','center','VerticalAlignment','middle','Rotation',rotation,'Color','k');
end

function writeFiles(fig,path)
print(fig,[path '.pdf'],'-dpdf','-painters');
print(fig,[path '.png'],'-dpng','-painters','-r300');
end

function checkRange(ticks,values,axisName)
assert(numel(ticks) >= 2 && all(isfinite(ticks)) && all(diff(ticks) > 0), ...
    'BITFig:Ticks','%s 轴至少需要两个严格递增的有限刻度。',axisName);
assert(all(values >= ticks(1) & values <= ticks(end),'all'), ...
    'BITFig:Range','数据超出 %s 轴范围，请调整 config.json 中的刻度。',axisName);
end

function font = chineseFont()
choices = {'SimSun','宋体','Songti SC','Noto Serif CJK SC','Source Han Serif SC','Microsoft YaHei','微软雅黑'};
idx = find(ismember(choices,listfonts),1);
if isempty(idx)
    warning('BITFig:Font','未找到常见中文字体，请核对图中汉字。');
    font = get(groot,'defaultAxesFontName');
else
    font = choices{idx};
end
end
