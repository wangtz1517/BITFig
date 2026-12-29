function bitfig_export(filename,x,y,names)
% BITFIG_EXPORT 将仿真结果或旧图的有序 Line 句柄交给 BITFig / TikZ。
%   bitfig_export('response.csv',t,[y1 y2],{'时间 (s)','实测','预测'})
%   bitfig_export('response.csv',[h1 h2],{'时间 (s)','实测','预测'})
% 每行一个采样点。保留原顺序和重复横坐标，不排序、不插值、不删行。
% 写入 UTF-8 CSV，双精度数保留 17 位有效数字。目标已存在时请换新文件名。

narginchk(3,4);
if nargin == 3
    names = y;
    handles = x;
    assert(isvector(handles) && ~isempty(handles) && all(isgraphics(handles,'line')), ...
        'BITFig:Handles','请按所需列顺序传入普通 Line 句柄向量。');
    x = samples(handles(1).XData);
    y = zeros(numel(x),numel(handles));
    for k = 1:numel(handles)
        assert(isequal(x,samples(handles(k).XData)),'BITFig:CommonX', ...
            '第 %d 条曲线的横坐标与首条不一致，请先核实采样位置。',k);
        values = samples(handles(k).YData);
        assert(numel(values) == numel(x),'BITFig:Length','第 %d 条曲线的 X 与 Y 长度不等。',k);
        y(:,k) = values;
    end
else
    x = samples(x);
    y = numericData(y);
    if isvector(y), y = y(:); end
    assert(size(y,1) == numel(x),'BITFig:Length','Y 每列对应一条曲线，行数应等于 X 的长度。');
end

if isstring(names) && ~any(ismissing(names),'all'), names = cellstr(names); end
assert(iscellstr(names) && isvector(names) && numel(names) == size(y,2)+1, ...
    'BITFig:Headers','请依次提供横轴列名和每条曲线的列名。');
for k = 1:numel(names)
    value = names{k};
    assert(isrow(value) && ~isempty(strtrim(value)),'BITFig:Headers','第 %d 个列名为空或无效。',k);
    if ~isempty(regexp(value,'[,"\r\n]','once'))
        names{k} = ['"' strrep(value,'"','""') '"'];
    end
end

% 先校验数据，再以独占方式创建目标，避免并发写入覆盖已有文件。
assert(isStringScalar(filename) || (ischar(filename) && isrow(filename)), ...
    'BITFig:Path','请提供单个 CSV 路径。');
[folder,base,ext] = fileparts(char(filename));
if isempty(folder), folder = pwd; end
[ok,info] = fileattrib(folder);
assert(ok && isscalar(info) && info.directory && ~isempty(base) && strcmpi(ext,'.csv'), ...
    'BITFig:Path','请指定已存在目录下的新 CSV 文件。');
path = fullfile(info.Name,[base ext]);
target = java.io.File(path);
assert(target.createNewFile(),'BITFig:Exists','目标已存在，请换新文件名。%s',path);
[fid,msg] = fopen(path,'w','n','UTF-8');
assert(fid >= 0,'BITFig:Write','无法打开文件。%s',msg);
cleanup = onCleanup(@() fclose(fid));
fprintf(fid,'%s\r\n',strjoin(names,','));
fmt = ['%.17g' repmat(',%.17g',1,size(y,2)) '\r\n'];
for first = 1:8192:numel(x)
    rows = first:min(first+8191,numel(x));
    fprintf(fid,fmt,[x(rows) y(rows,:)].');
end
[msg,code] = ferror(fid);
assert(code == 0,'BITFig:Write','写入未完成。%s',msg);
end

function x = samples(x)
assert(isvector(x) && numel(x) >= 2,'BITFig:Length','每条曲线至少需要两个采样点。');
x = numericData(x(:));
end

function y = numericData(y)
assert(isnumeric(y) && isreal(y) && ismatrix(y) && ~isempty(y) && all(isfinite(y),'all'), ...
    'BITFig:Data','请提供有限实数矩阵。请先核实缺失值、无穷值或复数的处理方式。');
if isinteger(y)
    assert(all(abs(y) <= flintmax,'all'),'BITFig:Precision','整数超出双精度安全范围。');
end
y = full(double(y));
end
