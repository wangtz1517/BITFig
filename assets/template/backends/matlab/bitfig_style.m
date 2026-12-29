function rgb = bitfig_style(ax, palette, curves, style)
% BITFIG_STYLE 对已有坐标轴、曲线使用 BITFig 样式，返回 12 行 RGB 色值。
%   h = plot(x,[y1 y2]); rgb = bitfig_style(gca,'H',h);
%   rgb = bitfig_style(gca,'A',[]);  % 只调轴样式，可用 rgb(1,:) 为柱图配色
%   省略 curves 时按绘制顺序处理轴上的 Line。已有参考线请勿传入 curves。

if nargin < 4
    path = fullfile(fileparts(fileparts(mfilename('fullpath'))),'style.json');
    style = jsondecode(fileread(path,'Encoding','UTF-8'));
end
if nargin < 3
    curves = flipud(findobj(ax,'Type','line'));
end
code = upper(char(palette));
assert(isfield(style.palettes,code),'BITFig:Palette','请指定 A 到 J 的配色。');
assert(numel(curves) <= numel(style.lines),'BITFig:Lines','每个轴最多使用八组线型。');
hex = char(style.palettes.(code));
rgb = [hex2dec(hex(:,2:3)),hex2dec(hex(:,4:5)),hex2dec(hex(:,6:7))]/255;
ink = sscanf(style.neutral{1},'#%2x%2x%2x').'/255;

% MATLAB 内向刻度长度以轴框长边为基准。
original = ax.Units;
ax.Units = 'points';
longSide = max(ax.Position(3:4));
ax.Units = original;
set(ax,'FontUnits','points','FontSize',style.tick_font,'FontName','Times New Roman', ...
    'LineWidth',style.axis_width,'TickDir','in','TickLength',[style.tick_length/longSide 0.025], ...
    'Layer','top','XColor',ink,'YColor',ink,'Box','on','Color','w', ...
    'XGrid','off','YGrid','off','XMinorGrid','off','YMinorGrid','off');
for label = [ax.XLabel, ax.YLabel]
    label.FontSize = style.axis_font;
end

% MATLAB 仅提供原生虚线、点划线和点线。第 5 至 8 条再用标记区分。
marker = struct('none','none','circle','o','square','s','triangle','^','diamond','d');
for i = 1:numel(curves)
    spec = style.lines(i);
    if isempty(spec.dash)
        dash = '-';
    elseif numel(spec.dash) >= 4
        dash = '-.';
    elseif spec.dash(1) <= 1
        dash = ':';
    else
        dash = '--';
    end
    set(curves(i),'Color',rgb(i,:),'LineWidth',spec.width, ...
        'LineStyle',dash,'Marker',marker.(spec.marker));
    if spec.size > 0
        face = [1 1 1];
        if spec.filled, face = rgb(i,:); end
        set(curves(i),'MarkerSize',spec.size,'MarkerEdgeColor',rgb(i,:),'MarkerFaceColor',face);
    end
end
end
